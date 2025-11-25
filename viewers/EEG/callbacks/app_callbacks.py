import dash
import os

os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'
from dash import html
from dash.dependencies import Input, Output, State
import base64
import tempfile
import zipfile
from dash.exceptions import PreventUpdate
from viewers.EEG.Data_helper import *
from viewers.EEG.visualize_utils import *
# This import brings 'custom_styles' (dict) and 'app_layout' (func) into scope
from viewers.EEG.layout.app_layout import *


# -----------------------
# Callbacks
# -----------------------
def app_callbacks(app):
    @app.callback(
        [Output('upload-output-message', 'children'),
         Output('upload-output-message', 'style'),
         Output('diagnose-button', 'style'),
         Output('data-loaded', 'data'),
         Output('signal-duration', 'data'),
         Output('max-segments', 'data')],
        [Input('upload-data', 'contents'),
         Input('upload-data', 'filename')],
        [State('upload-data', 'filename')]
    )
    def process_uploaded_files(contents, filename, state_filename):
        # 'custom_styles' is read from the global scope, no 'global' keyword needed
        global data_manager, plot_generator
        
        # REMOVED: The problematic line:
        # custom_styles = app_layout.custom_styles
        
        # Default styles (hidden)
        msg_style = {'display': 'none'}
        btn_style = {'display': 'none'}

        if contents is None:
            return html.Div("No files uploaded yet.", style={'color': '#7f8c8d'}), msg_style, btn_style, False, 0, 0

        _, content_string = contents.split(',')
        decoded = base64.b64decode(content_string)

        with tempfile.TemporaryDirectory() as tmpdir:
            zip_path = os.path.join(tmpdir, filename)
            with open(zip_path, 'wb') as f:
                f.write(decoded)

            with zipfile.ZipFile(zip_path, 'r') as archive:
                archive.extractall(tmpdir)
                extracted_files = archive.namelist()

                edf_file = None

                for f in extracted_files:
                    if f.endswith(".edf"):
                        edf_file = os.path.join(tmpdir, f)

                # 'custom_styles' is now correctly read from the global scope
                msg_style = {**custom_styles['outputCard'], 'display': 'block'}

                if edf_file is None:
                    return html.Div("No EDF file found in the archive.",
                                    style={'color': '#e74c3c'}), msg_style, btn_style, False, 0, 0

                # Initialize global instances
                data_manager = DataManager(edf_file)
                plot_generator = PlotGenerator(data_manager)

                # Calculate signal duration
                signal_duration = data_manager.total_samples / data_manager.original_sfreq

                # 'custom_styles' is now correctly read from the global scope
                btn_style = {**custom_styles['button'], 'marginTop': '10px', 'width': '100%', 'display': 'block'}
                
                message = html.Div([
                    html.P(f"✅ EDF file processed: {os.path.basename(edf_file)}", style={'color': '#27ae60'}),
                    html.P(f"⏱️ Signal duration: {signal_duration:.1f} seconds", style={'color': '#3498db'}),
                    html.P(f"📊 Total segments: {data_manager.n_segments}", style={'color': 'black'}),
                    html.P("Ready to diagnose. Press the button below.", style={'color': 'black'})
                ])

                return message, msg_style, btn_style, True, signal_duration, data_manager.n_segments

    @app.callback(
        [Output('diagnosis-output-message', 'children'),
         Output('diagnosis-output-message', 'style'),
         Output('segment-dropdown', 'options'),
         Output('segment-dropdown', 'value'),
         Output('diagnosis-complete', 'data')],
        [Input('diagnose-button', 'n_clicks')],
        [State('data-loaded', 'data')]
    )
    def run_diagnosis(n_clicks, data_loaded):
        global data_manager, plot_generator
        
        if n_clicks == 0 or not data_loaded:
            raise PreventUpdate

        # Run the diagnosis
        data_manager.run_diagnosis()
        
        # Create segment dropdown options
        segment_options = [
            {
                'label': f"Segment {i} ({s['start_time']:.1f}-{s['end_time']:.1f}s) - {'SEIZURE' if data_manager.segment_predictions[i]['is_seizure'] else 'Normal'}",
                'value': i
            }
            for i, s in enumerate(data_manager.segments)
        ]

        # Count seizures
        seizure_count = sum(1 for p in data_manager.segment_predictions if p['is_seizure'])

        message = html.Div([
            html.P(f"🩺 Diagnosis Complete.", style={'color': '#27ae60'}),
            html.P(f"⚠️ Seizures detected: {seizure_count}/{data_manager.n_segments}",
                   style={'color': '#e74c3c' if seizure_count > 0 else '#27ae60'})
        ])
        
        # REMOVED: The problematic and unnecessary check:
        # if 'custom_styles' not in globals():
        #      custom_styles = app_layout.custom_styles

        # 'custom_styles' is now correctly read from the global scope
        style = {**custom_styles['outputCard'], 'marginTop': '10px', 'display': 'block'}

        return message, style, segment_options, 0, True


    @app.callback(
        Output("summary-plot", "figure"),
        Input("diagnosis-complete", "data"), # Triggered by diagnosis completion
        State("data-loaded", "data") # Check if data is loaded
    )
    def update_summary(diagnosis_complete, data_loaded):
        global plot_generator

        if data_loaded and diagnosis_complete and plot_generator:
            return plot_generator.create_summary_plot()
        return {}

    # Continuous Playback Interval Speed Control
    @app.callback(
        Output('interval-component', 'interval'),
        Input('playback-speed', 'value')
    )
    def update_playback_interval(speed):
        # Convert speed to interval (slower speed = longer interval)
        # Base interval is 1000ms at 1x speed
        return int(1000 / speed)

    @app.callback(
        [Output('interval-component', 'disabled'),
         Output('playback-state', 'data')],
        [Input('play-button', 'n_clicks'),
         Input('stop-button', 'n_clicks')],
        [State('playback-state', 'data'),
         State('window-start', 'value')]
    )
    def control_playback(play_clicks, stop_clicks, state, window_start):
        ctx = dash.callback_context
        if not ctx.triggered:
            return True, state

        button_id = ctx.triggered[0]['prop_id'].split('.')[0]

        if button_id == 'play-button':
            state['playing'] = True
            state['current_time'] = window_start
            return False, state
        elif button_id == 'stop-button':
            state['playing'] = False
            return True, state

        return True, state

    @app.callback(
        Output('window-start', 'value'),
        [Input('interval-component', 'n_intervals')],
        [State('playback-state', 'data'),
         State('window-start', 'value'),
         State('window-length', 'value'),
         State('signal-duration', 'data')]
    )
    def update_playback_position(n, state, current_start, window_length, duration):
        if not state['playing'] or n is None:
            raise PreventUpdate

        # Move window forward by 1 second (interval handles speed multiplier)
        new_start = current_start + 1

        # Loop back to beginning if we reach the end
        if new_start + window_length > duration:
            new_start = 0

        return new_start

    @app.callback(
        Output("continuous-viewer", "figure"),
        [Input("continuous-channel", "value"),
         Input("window-start", "value"),
         Input("window-length", "value"),
         Input("data-loaded", "data"),
         Input("sampling-rate","value")]
    )
    def update_continuous_viewer(channel_idx, window_start, window_length, data_loaded,sampling_rate):
        global plot_generator

        if data_loaded and plot_generator:
            return plot_generator.create_continuous_viewer(channel_idx, window_start, window_length,sampling_rate)
        return {}

    @app.callback(
        Output("segment-plots", "figure"),
        [Input("segment-dropdown", "value"),
         Input("channel-dropdown", "value"),
         Input("data-loaded", "data")]
    )
    def update_segment_plots(segment_idx, channel_idx, data_loaded):
        global plot_generator

        if data_loaded and plot_generator and segment_idx is not None:
            # Check if predictions are available
            if len(data_manager.segment_predictions) > 0:
                 return plot_generator.create_segment_plots(segment_idx, channel_idx)
        return {}

    @app.callback(
        Output("crp-plot", "figure"),
        [Input("channel-1-dropdown", "value"),
         Input("channel-2-dropdown", "value"),
         Input("data-loaded", "data"),
         Input("ecg-colormap-select", "value")]
    )
    def update_crp(ch1_idx, ch2_idx, data_loaded, color):
        global plot_generator

        if data_loaded and plot_generator:
            return plot_generator.create_crp_plot(ch1_idx, ch2_idx, color)
        return {}
    
    # XOR Graph Playback Control
    @app.callback(
        [Output('xor-interval-component', 'disabled'),
        Output('xor-playback-state', 'data')],
        [Input('xor-play-button', 'n_clicks'),
        Input('xor-pause-button', 'n_clicks')],
        [State('xor-playback-state', 'data')]
    )
    def control_xor_playback(play_clicks, pause_clicks, state):
        ctx = dash.callback_context
        if not ctx.triggered:
            return True, state

        button_id = ctx.triggered[0]['prop_id'].split('.')[0]

        if button_id == 'xor-play-button':
            state['playing'] = True
            # Start from segment 1 (to show XOR between 0 and 1)
            if state.get('current_segment', 0) == 0:
                state['current_segment'] = 1
            return False, state
        elif button_id == 'xor-pause-button':
            state['playing'] = False
            return True, state

        return True, state

    # XOR Graph Segment Advancement
    @app.callback(
        Output('xor-playback-state', 'data', allow_duplicate=True),
        [Input('xor-interval-component', 'n_intervals')],
        [State('xor-playback-state', 'data'),
        State('max-segments', 'data')],
        prevent_initial_call=True
    )
    def advance_xor_segment(n, state, max_segments):
        if not state['playing'] or n is None or max_segments == 0:
            raise PreventUpdate

        # Move to next segment
        current_seg = state['current_segment']
        next_seg = current_seg + 1

        # Loop back to segment 1 (not 0) if we reach the end
        if next_seg >= max_segments:
            next_seg = 1

        state['current_segment'] = next_seg
        return state

    # XOR Graph Update based on interval speed
    @app.callback(
        Output('xor-interval-component', 'interval'),
        Input('xor-speed', 'value')
    )
    def update_xor_interval(speed):
        # Convert speed to interval (slower speed = longer interval)
        # Base interval is 1000ms at 1x speed
        return int(1000 / speed)

    # XOR Graph Rendering
    @app.callback(
        Output("xor-graph", "figure"),
        [Input("xor-channel", "value"),
        Input("xor-threshold", "value"),
        Input("xor-playback-state", "data"),
        Input("data-loaded", "data")]
    )
    def update_xor_graph(channel_idx, threshold, xor_state, data_loaded):
        global plot_generator
        
        if data_loaded and plot_generator:
            # Check if segments are loaded (which happens after diagnosis)
            if len(data_manager.segments) > 0:
                current_segment = xor_state.get('current_segment', 0)
                return plot_generator.create_continuous_xor_graph(
                    channel_idx, 
                    current_segment, 
                    threshold
                )
        return {}
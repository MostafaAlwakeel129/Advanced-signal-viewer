import os
import dash
import numpy as np
import base64
import io
import plotly.graph_objs as go
from dash import Input, Output, State
from viewers.ecg.config import (
    SAMPLING_FREQUENCY,
    STATIC_DURATION,
    ICU_WINDOW_DURATION,
    ICU_SCROLL_STEP,
    CONTINUOUS_DEFAULT_WINDOW,
    CONTINUOUS_UPDATE_INTERVAL,
    PHASE_SPACE_WINDOW_DURATION,
    DEFAULT_PHASE_SPACE_CHANNEL_1,
    DEFAULT_PHASE_SPACE_CHANNEL_2,
    DEFAULT_COLORMAP,
    XOR_CHUNKS_DEFAULT_PERIOD,
    XOR_CHUNKS_DEFAULT_DURATION,
    POLAR_DEFAULT_WINDOW
)
from viewers.ecg.models import model_2d_predictor, ECG2DPredictor
from viewers.ecg.utils.signal_processing import get_heartbeat_info
from viewers.ecg.utils.visualization import (
    create_static_dynamic_plot,
    create_continuous_plot,
    create_xor_chunks_plot,
    create_polar_new_plot,
    create_phase_space_plot_with_colormap, create_polar_time_domain_plot
)
from viewers.ecg.utils.visualization_xor_continuous import create_xor_continuous_plot



def register_graph_callbacks(app, data_loader, predictor):
    """Register all graph callbacks"""


    # Initialize 2D predictor with error handling
    model_2d_predictor = None
    #
    # try:
    #
    #     model_2d_predictor = ECG2DPredictor(
    #         model_path='viewers/ecg/data&model/xor_classifier_pytorch_best.pth',  # Changed filename
    #         framework='pytorch',
    #         num_classes=5  # Match your training config
    #     )
    #
    #     if not model_2d_predictor.is_loaded():
    #         print("⚠️  2D model predictor created but model not loaded")
    #         model_2d_predictor = None
    #     else:
    #         print("✅ 2D model predictor ready for inference")
    #
    # except Exception as e:
    #     print(f"⚠️  2D model initialization failed: {e}")
    #     import traceback
    #     traceback.print_exc()
    #     model_2d_predictor = None

    # Upload callback - UPDATED messages
    @app.callback(
        [Output('ecg-upload-status', 'children'),
         Output('ecg-upload-status', 'style'),
         Output('ecg-record-select', 'options'),
         Output('ecg-record-select', 'value')],
        Input('ecg-upload-data', 'contents'),
        State('ecg-upload-data', 'filename')
    )
    def handle_file_upload(contents, filename):
        if contents is None:
            return "", {'display': 'none'}, dash.no_update, dash.no_update

        import base64
        import io

        try:
            content_type, content_string = contents.split(',')
            decoded = base64.b64decode(content_string)

            if filename.endswith('.zip'):
                temp_path = f'temp_{filename}'
                with open(temp_path, 'wb') as f:
                    f.write(decoded)
                success, message = data_loader.load_from_zip(temp_path)
                os.remove(temp_path)
            elif filename.endswith('.npz'):
                success, message = data_loader.load_from_npz(io.BytesIO(decoded))
            else:
                return "❌ Please upload .zip or .npz file", {
                    'color': 'red', 'display': 'block'
                }, dash.no_update, dash.no_update

            if success:
                num_records = data_loader.get_num_records()
                data_info = data_loader.get_data_info()
                source_rate = data_info['source_sampling_rate']

                options = [{"label": f"Record {i}", "value": i} for i in range(num_records)]

                return (
                    f"✅ {message}",
                    {'color': 'green', 'display': 'block', 'marginTop' : '10px'},
                    options,
                    0
                )
            else:
                return (
                    f"❌ {message}",
                    {'color': 'red', 'display': 'block'},
                    dash.no_update,
                    dash.no_update
                )

        except Exception as e:
            return (
                f"❌ Error: {str(e)}",
                {'color': 'red', 'display': 'block'},
                dash.no_update,
                dash.no_update
            )

    @app.callback(
        [Output('ecg-record-select', 'options', allow_duplicate=True),
         Output('ecg-record-select', 'value', allow_duplicate=True),
         Output('ecg-upload-status', 'children', allow_duplicate=True),
         Output('ecg-upload-status', 'style', allow_duplicate=True)],
        Input('ecg-data-source-select', 'value'),
        prevent_initial_call=True
    )
    def switch_data_source(source):
        if source == 'preloaded':
            # Reload original data (now just one dataset!)
            success = data_loader.reload_original()

            if success:
                num_records = data_loader.get_num_records()
                options = [{"label": f"Record {i}", "value": i} for i in range(num_records)]

                # Get source rate
                data_info = data_loader.get_data_info()
                source_rate = data_info['source_sampling_rate']

                return (
                    options,
                    0,
                    f"✅ Preloaded data restored - {num_records} records at {source_rate}Hz",
                    {'color': 'green', 'display': 'block'}
                )
            else:
                return (
                    dash.no_update,
                    dash.no_update,
                    "❌ Error loading preloaded data",
                    {'color': 'red', 'display': 'block'}
                )
        else:
            return dash.no_update, dash.no_update, "", {'display': 'none'}


    # Signal length store
    @app.callback(
        Output("ecg-signal-length", "data"),
        [Input("ecg-record-select", "value"),
         Input("ecg-sampling-rate-slider", "value")]
    )
    def update_signal_length(record_index, sampling_rate):
        try:
            # Use sampling_rate parameter
            _, signal, _, _, actual_fs = data_loader.get_record(record_index, sampling_rate)
            return len(signal) / actual_fs
        except:
            return 0

    # Continuous position auto-advance
    @app.callback(
        Output("ecg-continuous-position", "value", allow_duplicate=True),
        [Input("ecg-interval", "n_intervals")],
        [State("ecg-mode-select", "value"),
         State("ecg-continuous-position", "value"),
         State("ecg-continuous-position", "max"),
         State("ecg-continuous-playing", "data"),
         State("ecg-continuous-speed", "value")],
        prevent_initial_call=True
    )
    def update_continuous_position(n_intervals, mode, current_position, max_position, is_playing, speed):
        if mode == 'continuous' and is_playing:
            time_step = (CONTINUOUS_UPDATE_INTERVAL / 1000.0) * speed
            new_position = current_position + time_step
            return 0 if new_position >= max_position else new_position
        return dash.no_update

    # Auto-advance polar position when playing
    @app.callback(
        Output("ecg-polar-position", "data", allow_duplicate=True),
        [Input("ecg-interval", "n_intervals"), Input("ecg-mode-select", "value")],
        [State("ecg-polar-position", "data"), State("ecg-polar-playing", "data"),
         State("ecg-signal-length", "data"), State("ecg-polar-window", "value")],
        prevent_initial_call=True
    )
    def update_polar_position(n_intervals, mode, current_position, is_playing, signal_length, window):
        if mode == 'polar_new' and is_playing and signal_length > 0:
            # Advance by 0.1 seconds per interval
            new_position = current_position + 0.1
            max_position = signal_length - (window or 5.0)

            # Stop at end (don't loop automatically)
            if new_position >= max_position:
                return max_position
            return new_position
        return dash.no_update

    # 2D Model Diagnosis
    @app.callback(
        Output("ecg-diagnosis-2d-output", "children"),
        Input("ecg-diagnose-2d-btn", "n_clicks"),
        [State("ecg-record-select", "value"),
         State("ecg-xor-chunks-channel", "value"),
         State("ecg-xor-chunk-period", "value"),
         State("ecg-xor-duration", "value"),
         State("ecg-xor-chunks-threshold", "value"),
         State("ecg-sampling-rate-slider", "value")],  # ADD THIS
        prevent_initial_call=True
    )
    def diagnose_2d(n_clicks, record_index, channel, chunk_period, duration, threshold, sampling_rate):
        """Diagnose using 2D XOR image model"""
        if model_2d_predictor is None:
            return "❌ 2D Model not loaded. Please train and load the model first."

        if record_index is None:
            return "⚠️ Please select a record first"

        try:
            # Get signal at selected sampling rate
            _, signal, _, _, actual_fs = data_loader.get_record(record_index, sampling_rate)

            # Set defaults
            channel = channel if channel is not None else 0
            chunk_period = chunk_period if chunk_period is not None else 5.0
            duration = duration if duration is not None else 10.0
            threshold = threshold if threshold is not None else 0.05

            # Predict using 2D model (uses actual_fs)
            result = model_2d_predictor.predict(
                signal=signal,
                fs=actual_fs,
                channel=channel,
                chunk_period=chunk_period,
                duration=duration,
                threshold=threshold
            )

            if result['success']:
                warning = f" (at {actual_fs}Hz)" if actual_fs != 100 else ""
                return f"🖼️ 2D Model: {result['label']} (Conf: {result['confidence']:.2%}){warning}"
            else:
                return f"❌ 2D Error: {result['error']}"

        except Exception as e:
            return f"❌ Error: {str(e)}"

    # XOR Continuous auto-advance
    @app.callback(
        [Output("ecg-xor-current-step", "data", allow_duplicate=True),
         Output("ecg-xor-playing", "data", allow_duplicate=True)],
        [Input("ecg-interval", "n_intervals")],
        [State("ecg-mode-select", "value"),
         State("ecg-xor-mode", "value"),
         State("ecg-xor-playing", "data"),
         State("ecg-xor-current-step", "data")],
        prevent_initial_call=True
    )
    def advance_xor_step(n_intervals, mode, xor_mode, is_playing, current_step):
        if mode == 'xor_chunks' and xor_mode == 'continuous' and is_playing:
            # 5 chunks = 4 comparisons (steps 0-3)
            total_steps = 4

            # Advance to next step
            next_step = current_step + 1

            # Stop at the end
            if next_step >= total_steps:
                return total_steps - 1, False  # Stop at last step

            return next_step, dash.no_update
        return dash.no_update, dash.no_update

    # INITIAL GRAPH RENDER - Handles first time a record is selected
    @app.callback(
        [Output("ecg-graph", "figure", allow_duplicate=True),
         Output("ecg-diagnosis-output", "children", allow_duplicate=True),
         Output("ecg-bpm-output", "children", allow_duplicate=True),
         Output("ecg-polar-cumulative-data", "data", allow_duplicate=True),
         Output("ecg-polar-time-graph", "figure", allow_duplicate=True),
         Output("ecg-graph", "style", allow_duplicate=True)],
        [Input("ecg-record-select", "value")],
        [State("ecg-channel-select", "value"),
         State("ecg-mode-select", "value"),
         State("ecg-sampling-rate-slider", "value")],
        prevent_initial_call=True
    )
    def initial_graph_render(record_index, selected_channels, mode,sampling_rate):
        """Render graph when record is first selected"""
        if record_index is None:
            return dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update

        graph_style = {
            'height': '70vh',
            'border': '2px solid #dee2e6',
            'borderRadius': '8px',
            'backgroundColor': 'white'
        }
        try:
            metadata, signal, signal_scaled, target, actual_fs = data_loader.get_record(record_index, sampling_rate)

            # Calculate BPM
            _, _, bpm = get_heartbeat_info(signal, SAMPLING_FREQUENCY, lead=1)
            bpm_text = f"BPM: {bpm:.1f}" if bpm else "BPM: N/A"

            # Default to static mode display
            fs = SAMPLING_FREQUENCY
            if mode == 'static' or mode is None:
                window_size = int(STATIC_DURATION * fs)
                start_idx, end_idx = 0, min(window_size, len(signal))
                t = np.arange(start_idx, end_idx) / fs
                signal_window = signal[start_idx:end_idx, :]

                # Use default channels if none selected
                if not selected_channels:
                    selected_channels = [0, 1]

                fig = create_static_dynamic_plot(signal_window, t, selected_channels, record_index,
                                                 start_idx, end_idx, fs, 'static')
                return fig, "", bpm_text, [], go.Figure(), graph_style
            else:
                # For other modes, trigger the main callback
                return dash.no_update, dash.no_update, bpm_text, [], go.Figure(), graph_style

        except Exception as e:
            return go.Figure(), f"Error: {str(e)}", "BPM: N/A", [], go.Figure(), graph_style


    @app.callback(
        Output("ecg-diagnosis-output", "children", allow_duplicate=True),
        Input("ecg-diagnose-btn", "n_clicks"),
        [State("ecg-record-select", "value"),
         State("ecg-sampling-rate-slider", "value")],
        prevent_initial_call=True
    )
    def diagnose_with_resampling(n_clicks, record_index, sampling_rate):
        """Diagnose with automatic resampling and scaling"""

        if record_index is None:
            return "⚠️ Please select a record first"

        try:
            # Get UNSCALED signal at user-selected rate
            metadata, signal_unscaled, _, target, actual_fs = data_loader.get_record(record_index, sampling_rate)

            # Prepare for model: resample to 100Hz + scale
            signal_scaled = data_loader.prepare_for_model(signal_unscaled, actual_fs)

            # Predict
            result = predictor.predict(metadata, signal_scaled)

            if result['success']:
                # Show warning if resampled or if no scaler
                warning = ""
                if actual_fs != 100:
                    warning += f" ⚠️ (Resampled {actual_fs}Hz→100Hz)"
                if data_loader.scaler is None:
                    warning += " ⚠️ (No scaler - may be inaccurate)"

                return f"Diagnosis: {result['label']} (Confidence: {result['confidence']:.1%}){warning}"
            else:
                return f"Diagnosis Error: {result['error']}"

        except Exception as e:
            import traceback
            traceback.print_exc()
            return f"❌ Error: {str(e)}"

    # Main graph callback
    @app.callback(
        [Output("ecg-graph", "figure"),
         Output("ecg-diagnosis-output", "children"),
         Output("ecg-bpm-output", "children"),
         Output("ecg-polar-cumulative-data", "data", allow_duplicate=True),
         Output("ecg-polar-time-graph", "figure"),
         Output("ecg-graph", "style"),
         Output("ecg-current-fs", "data")],
        [Input("ecg-interval", "n_intervals"),
         Input("ecg-channel-select", "value"),
         Input("ecg-mode-select", "value"),
         Input("ecg-diagnose-btn", "n_clicks"),
         Input("ecg-record-select", "value"),
         Input("ecg-continuous-position", "value"),
         Input("ecg-continuous-zoom", "value"),
         Input("ecg-continuous-speed", "value"),
         Input("ecg-xor-chunks-channel", "value"),
         Input("ecg-xor-chunk-period", "value"),
         Input("ecg-xor-duration", "value"),
         Input("ecg-xor-chunks-threshold", "value"),
         Input("ecg-xor-mode", "value"),
         Input("ecg-xor-playing", "data"),
         Input("ecg-xor-current-step", "data"),
         Input("ecg-xor-speed", "value"),
         Input("ecg-polar-channel", "value"),
         Input("ecg-polar-window", "value"),
         Input("ecg-polar-mode", "value"),
         Input("ecg-polar-playing", "data"),
         Input("ecg-polar-position", "data"),
         Input("ecg-phase-space-channel-1", "value"),
         Input("ecg-phase-space-channel-2", "value"),
         Input("ecg-phase-space-resolution", "value"),
         Input("ecg-colormap-select", "value"),
         Input("ecg-sampling-rate-slider", "value")],
        [State("ecg-diagnosis-output", "children"),
         State("ecg-bpm-output", "children"),
         State("ecg-polar-cumulative-data", "data")],
        prevent_initial_call=True
    )
    def update_graph(n_intervals, selected_channels, mode, diagnose_clicks, record_index,
                     continuous_position, continuous_zoom, continuous_speed,
                     xor_channel, xor_period, xor_duration, xor_threshold,
                     xor_mode, xor_playing, xor_current_step, xor_speed,
                     polar_channel, polar_window, polar_mode, polar_playing,
                     polar_position, phase_ch1, phase_ch2, phase_resolution, colormap,
                     sampling_rate,current_diagnosis, current_bpm, polar_cumulative):

        # Handle no record selected
        if record_index is None:
            empty_fig = go.Figure()
            empty_fig.add_annotation(
                text="Please select a record to begin",
                xref="paper", yref="paper",
                x=0.5, y=0.5,
                showarrow=False,
                font=dict(size=16, color="gray")
            )
            graph_style = {
                'height': '70vh',
                'border': '2px solid #dee2e6',
                'borderRadius': '8px',
                'backgroundColor': 'white'
            }
            return empty_fig, "", "BPM: N/A", [], go.Figure(), graph_style, 100

        # Mode based dimensions
        if mode == 'phase_space':
            # Square dimensions for phase space
            graph_style = {
                'height': '70vh',
                'width': '70vh',
                'border': '2px solid #dee2e6',
                'borderRadius': '8px',
                'backgroundColor': 'white'
            }
        else:
            # Normal full-width dimensions for all other modes
            graph_style = {
                'height': '70vh',
                'width': '100%',
                'border': '2px solid #dee2e6',
                'borderRadius': '8px',
                'backgroundColor': 'white'
            }

        ctx = dash.callback_context
        triggered_id = ctx.triggered[0]['prop_id'].split('.')[0] if ctx.triggered else None

        # Set defaults for None values
        sampling_rate = sampling_rate if sampling_rate is not None else 100
        continuous_position = continuous_position if continuous_position is not None else 0
        continuous_zoom = continuous_zoom if continuous_zoom is not None else CONTINUOUS_DEFAULT_WINDOW
        continuous_speed = continuous_speed if continuous_speed is not None else 1.0
        xor_channel = xor_channel if xor_channel is not None else 0
        xor_period = xor_period if xor_period is not None else XOR_CHUNKS_DEFAULT_PERIOD
        xor_duration = xor_duration if xor_duration is not None else XOR_CHUNKS_DEFAULT_DURATION
        xor_threshold = xor_threshold if xor_threshold is not None else 0.05
        xor_mode = xor_mode if xor_mode is not None else 'static'
        xor_playing = xor_playing if xor_playing is not None else False
        xor_current_step = xor_current_step if xor_current_step is not None else 0
        xor_speed = xor_speed if xor_speed is not None else 1.0
        polar_channel = polar_channel if polar_channel is not None else 0
        polar_window = polar_window if polar_window is not None else POLAR_DEFAULT_WINDOW
        polar_mode = polar_mode if polar_mode is not None else 'latest'
        phase_ch1 = phase_ch1 if phase_ch1 is not None else DEFAULT_PHASE_SPACE_CHANNEL_1
        phase_ch2 = phase_ch2 if phase_ch2 is not None else DEFAULT_PHASE_SPACE_CHANNEL_2
        phase_resolution = phase_resolution if phase_resolution is not None else 0.1
        colormap = colormap if colormap is not None else DEFAULT_COLORMAP
        polar_cumulative = polar_cumulative if polar_cumulative is not None else []
        polar_position = polar_position if polar_position is not None else 0

        # Load data based on sampling rate
        try:
            metadata, signal, signal_scaled, target, actual_fs = data_loader.get_record(record_index, sampling_rate)
        except Exception as e:
            error_fig = go.Figure()
            error_fig.add_annotation(
                text=f"Error loading data: {str(e)}",
                xref="paper", yref="paper",
                x=0.5, y=0.5,
                showarrow=False,
                font=dict(size=14, color="red")
            )
            return error_fig, f"Error: {e}", "BPM: N/A", [], go.Figure(), graph_style, 100

        # Use actual_fs instead of hardcoded SAMPLING_FREQUENCY
        fs = actual_fs

        # BPM calculation
        if triggered_id == "ecg-record-select" or triggered_id == "ecg-sampling-rate-slider":
            _, _, bpm = get_heartbeat_info(signal, fs, lead=1)  # Use fs
            bpm_text = f"BPM: {bpm:.1f}" if bpm else "BPM: N/A"
        else:
            bpm_text = current_bpm if current_bpm else "BPM: N/A"

        # Diagnosis - handled separately
        if triggered_id == "ecg-diagnose-btn" and diagnose_clicks and diagnose_clicks > 0:
            pass

        # Check channels for modes that need them
        if not selected_channels and mode not in ['xor_chunks', 'polar_new', 'phase_space']:
            no_channel_fig = go.Figure()
            no_channel_fig.add_annotation(
                text="Please select at least one lead",
                xref="paper", yref="paper",
                x=0.5, y=0.5,
                showarrow=False,
                font=dict(size=16, color="orange")
            )
            return no_channel_fig, current_diagnosis or "", bpm_text, polar_cumulative, go.Figure(), graph_style, fs

        # Modes
        try:
            # === STATIC MODE ===
            if mode == 'static':
                window_size = int(STATIC_DURATION * fs)
                start_idx, end_idx = 0, min(window_size, len(signal))
                t = np.arange(start_idx, end_idx) / fs
                signal_window = signal[start_idx:end_idx, :]
                fig = create_static_dynamic_plot(signal_window, t, selected_channels, record_index,
                                                 start_idx, end_idx, fs, 'static')
                return fig, current_diagnosis or "", bpm_text, polar_cumulative, go.Figure(), graph_style, fs

            # === CONTINUOUS MODE ===
            elif mode == 'continuous':
                window_size = int(continuous_zoom * fs)
                start_idx = int(continuous_position * fs)
                end_idx = min(start_idx + window_size, len(signal))

                if end_idx >= len(signal):
                    end_idx = len(signal)
                    start_idx = max(0, end_idx - window_size)

                t = np.arange(start_idx, end_idx) / fs
                signal_window = signal[start_idx:end_idx, :]

                fig = create_continuous_plot(
                    signal_window, t, selected_channels, record_index,
                    start_idx, end_idx, fs, continuous_zoom, continuous_speed
                )

                return fig, current_diagnosis or "", bpm_text, polar_cumulative, go.Figure(), graph_style, fs

            # === XOR CHUNKS MODE ===
            elif mode == 'xor_chunks':
                if xor_mode == 'static':
                    fig = create_xor_chunks_plot(signal, fs, xor_channel, xor_period, xor_duration,
                                                 xor_threshold, record_index)
                    return fig, current_diagnosis or "", bpm_text, polar_cumulative, go.Figure(), graph_style, fs
                else:
                    fig, total_steps = create_xor_continuous_plot(
                        signal=signal,
                        fs=fs,
                        channel=xor_channel,
                        record_index=record_index,
                        current_step=xor_current_step,
                        total_duration=10.0,
                        chunk_size=2.0,
                        threshold=xor_threshold
                    )
                    return fig, current_diagnosis or "", bpm_text, polar_cumulative, go.Figure(), graph_style, fs

            # === POLAR MODE ===
            elif mode == 'polar_new':
                window_size = int(polar_window * fs)

                if polar_playing:
                    start_idx = int(polar_position * fs)
                    end_idx = min(start_idx + window_size, len(signal))
                    if end_idx > len(signal):
                        start_idx = max(0, len(signal) - window_size)
                        end_idx = len(signal)
                else:
                    start_idx = int(polar_position * fs)
                    end_idx = min(start_idx + window_size, len(signal))
                    if end_idx > len(signal):
                        start_idx = max(0, len(signal) - window_size)
                        end_idx = len(signal)

                t = np.arange(start_idx, end_idx) / fs
                signal_window = signal[start_idx:end_idx, :]
                is_cumulative = (polar_mode == 'cumulative')

                fig_polar, new_cumulative = create_polar_new_plot(signal_window, t, polar_channel, record_index,
                                                                  start_idx, end_idx, fs, is_cumulative,
                                                                  polar_cumulative)
                fig_time = create_polar_time_domain_plot(signal_window, t, polar_channel, record_index,
                                                         start_idx, end_idx, fs)

                return fig_polar, current_diagnosis or "", bpm_text, new_cumulative, fig_time, graph_style, fs

            # === PHASE SPACE MODE ===
            elif mode == 'phase_space':
                window_size = int(PHASE_SPACE_WINDOW_DURATION * fs)
                start_idx, end_idx = 0, min(window_size, len(signal))
                signal_window = signal[start_idx:end_idx, :]
                fig = create_phase_space_plot_with_colormap(signal_window, phase_ch1, phase_ch2, record_index,
                                                            start_idx, end_idx, fs, phase_resolution, colormap)
                return fig, current_diagnosis or "", bpm_text, polar_cumulative, go.Figure(), graph_style, fs

            else:
                unknown_fig = go.Figure()
                unknown_fig.add_annotation(
                    text=f"Unknown mode: {mode}",
                    xref="paper", yref="paper",
                    x=0.5, y=0.5,
                    showarrow=False,
                    font=dict(size=16, color="red")
                )
                return unknown_fig, current_diagnosis or "", bpm_text, polar_cumulative, go.Figure(), graph_style, fs

        except Exception as e:
            import traceback
            traceback.print_exc()
            error_fig = go.Figure()
            error_fig.add_annotation(
                text=f"Error rendering graph: {str(e)}",
                xref="paper", yref="paper",
                x=0.5, y=0.5,
                showarrow=False,
                font=dict(size=14, color="red")
            )
            return error_fig, f"Error: {str(e)}", bpm_text, polar_cumulative, go.Figure(), graph_style, fs


from dash import Input, Output, State, html



def register_ui_callbacks(app):
    """Register all UI control callbacks"""

    # Show/hide mode-specific controls
    @app.callback(
        [Output("ecg-continuous-controls", "style"),
         Output("ecg-xor-chunks-controls", "style"),
         Output("ecg-polar-controls", "style"),
         Output("ecg-phase-space-controls", "style")],
        Input("ecg-mode-select", "value")
    )
    def show_mode_controls(mode):
        """Show/hide controls based on selected mode"""
        continuous_style = {"display": "block"} if mode == 'continuous' else {"display": "none"}
        xor_style = {"display": "block"} if mode == 'xor_chunks' else {"display": "none"}
        polar_style = {"display": "block"} if mode == 'polar_new' else {"display": "none"}
        phase_style = {"display": "block"} if mode == 'phase_space' else {"display": "none"}

        return continuous_style, xor_style, polar_style, phase_style


    # === Continuous Viewer Controls ===
    @app.callback(Output("ecg-continuous-speed-display", "children"), Input("ecg-continuous-speed", "value"))
    def update_speed_display(speed):
        return f"{speed:.1f}x"

    @app.callback(Output("ecg-continuous-zoom-display", "children"), Input("ecg-continuous-zoom", "value"))
    def update_zoom_display(zoom):
        return f"{zoom:.1f}s"

    @app.callback(Output("ecg-continuous-position-display", "children"), Input("ecg-continuous-position", "value"))
    def update_position_display(position):
        return f"{position:.1f}s"

    @app.callback(
        [Output("ecg-continuous-position", "max"), Output("ecg-continuous-position", "marks")],
        [Input("ecg-signal-length", "data"), Input("ecg-continuous-zoom", "value")]
    )
    def update_position_slider(signal_length, zoom):
        if signal_length == 0:
            return 100, {}
        max_position = max(0, signal_length - zoom)
        step = 2 if signal_length <= 20 else (10 if signal_length <= 60 else 20)
        marks = {i: f"{i}s" for i in range(0, int(signal_length) + 1, step)}
        return max_position, marks

    @app.callback(
        [Output("ecg-continuous-playing", "data"), Output("ecg-continuous-play-pause", "children"), Output("ecg-continuous-play-pause", "color")],
        Input("ecg-continuous-play-pause", "n_clicks"),
        State("ecg-continuous-playing", "data"),
        prevent_initial_call=True
    )
    def toggle_continuous_playback(n_clicks, is_playing):
        new_state = not is_playing
        return (True, "⏸ Pause", "warning") if new_state else (False, "▶ Play", "success")

    @app.callback(Output("ecg-continuous-position", "value", allow_duplicate=True), Input("ecg-continuous-reset", "n_clicks"), prevent_initial_call=True)
    def reset_continuous_position(n_clicks):
        return 0

    @app.callback(
        Output("ecg-continuous-position", "value", allow_duplicate=True),
        Input("ecg-continuous-pan-left", "n_clicks"),
        [State("ecg-continuous-position", "value"), State("ecg-continuous-position", "max")],
        prevent_initial_call=True
    )
    def pan_left(n_clicks, current_position, max_position):
        from viewers.ecg.config import CONTINUOUS_PAN_STEP
        return max(0, current_position - CONTINUOUS_PAN_STEP)

    @app.callback(
        Output("ecg-continuous-position", "value", allow_duplicate=True),
        Input("ecg-continuous-pan-right", "n_clicks"),
        [State("ecg-continuous-position", "value"), State("ecg-continuous-position", "max")],
        prevent_initial_call=True
    )
    def pan_right(n_clicks, current_position, max_position):
        from viewers.ecg.config import CONTINUOUS_PAN_STEP
        return min(max_position, current_position + CONTINUOUS_PAN_STEP)

    # === XOR Chunks Controls ===
    @app.callback(Output("ecg-xor-chunk-period-display", "children"), Input("ecg-xor-chunk-period", "value"))
    def update_xor_period_display(period):
        return f"{period:.1f}s"

    @app.callback(Output("ecg-xor-duration-display", "children"), Input("ecg-xor-duration", "value"))
    def update_xor_duration_display(duration):
        return f"{duration:.0f}s"

    @app.callback(Output("ecg-xor-threshold-display", "children"), Input("ecg-xor-chunks-threshold", "value"))
    def update_xor_threshold_display(threshold):
        return f"{threshold:.2f}mV"

    # === Polar Controls ===
    @app.callback(Output("ecg-polar-window-display", "children"), Input("ecg-polar-window", "value"))
    def update_polar_window_display(window):
        return f"{window:.1f}s"

    @app.callback(
        [Output("ecg-polar-playing", "data"),
         Output("ecg-polar-play-pause", "children"),
         Output("ecg-polar-play-pause", "color")],
        Input("ecg-polar-play-pause", "n_clicks"),
        State("ecg-polar-playing", "data"),
        prevent_initial_call=True
    )
    def toggle_polar_playback(n_clicks, is_playing):
        new_state = not is_playing
        return (True, "⏸ Pause", "warning") if new_state else (False, "▶ Play", "success")

    @app.callback(
        [Output("ecg-polar-cumulative-data", "data", allow_duplicate=True),
         Output("ecg-polar-position", "data")],
        Input("ecg-polar-reset", "n_clicks"),
        prevent_initial_call=True
    )
    def reset_polar_cumulative(n_clicks):
        return [], 0  # Reset

    # === Phase Space Controls ===
    @app.callback(Output("ecg-phase-resolution-display", "children"), Input("ecg-phase-space-resolution", "value"))
    def update_phase_resolution_display(resolution):
        return f"{resolution:.2f}mV"


    # === Data Source Toggle ===
    @app.callback(
        Output('ecg-upload-container', 'style'),
        Input('ecg-data-source-select', 'value')
    )
    def toggle_upload_visibility(source):
        if source == 'upload':
            return {'display': 'block'}
        return {'display': 'none'}

        # Show/hide polar time domain view
    @app.callback(
        Output('ecg-polar-time-view', 'style'),
        Input('ecg-mode-select', 'value')
    )
    def toggle_polar_time_view(mode):
        if mode == 'polar_new':
            return {'display': 'block'}
        return {'display': 'none'}


    # === SAMPLING RATE CONTROLS ===
    @app.callback(
        Output("ecg-sampling-rate-display", "children"),
        Input("ecg-sampling-rate-slider", "value")
    )
    def update_sampling_rate_display(rate):
        """Update the sampling rate display"""
        return f"{rate} Hz"


    # === show_aliasing_warning callback ===
    @app.callback(
        [Output('ecg-aliasing-warning', 'children'),
         Output('ecg-aliasing-warning', 'style'),
         Output("ecg-sampling-rate-display", "style")],
        Input('ecg-sampling-rate-slider', 'value')
    )
    def show_aliasing_warning(sampling_rate):
        """Show warning/info based on selected sampling rate"""

        # Handle None case
        if sampling_rate is None:
            sampling_rate = 100

        nyquist = sampling_rate / 2

        if sampling_rate < 80:
            # Severe aliasing - RED
            warning_text = html.Div([
                html.H6("🔴 SEVERE ALIASING WARNING",
                        style={'color': '#c0392b', 'marginBottom': '10px'}),
                html.P([
                    f"Nyquist frequency: {nyquist}Hz (need ≥40Hz for ECG)",
                    html.Br(),
                    f"At {sampling_rate}Hz, you will see significant signal distortion.",
                    html.Br(),
                    html.B("Diagnosis accuracy will be severely degraded.")
                ])
            ])
            box_style = {
                'marginTop': '15px',
                'padding': '12px',
                'backgroundColor': '#f8d7da',
                'borderRadius': '5px',
                'border': '2px solid #f5c6cb',
                'display': 'block',
                'fontSize': '13px'
            }
            display_style = {
                'fontSize': '20px',
                'color': '#c0392b',
                'fontWeight': 'bold',
                'padding': '5px 10px',
                'backgroundColor': '#f8d7da',
                'borderRadius': '5px',
                'display': 'inline-block',
                'marginTop': '5px'
            }
            return warning_text, box_style, display_style

        elif sampling_rate < 100:
            # Moderate aliasing - YELLOW
            warning_text = html.Div([
                html.H6("🟡 ALIASING RISK",
                        style={'color': '#f39c12', 'marginBottom': '10px'}),
                html.P([
                    f"Nyquist frequency: {nyquist}Hz",
                    html.Br(),
                    f"Sampling at {sampling_rate}Hz is below the model training rate (100Hz).",
                    html.Br(),
                    "You may observe some signal degradation and reduced diagnosis accuracy."
                ])
            ])
            box_style = {
                'marginTop': '15px',
                'padding': '12px',
                'backgroundColor': '#fff3cd',
                'borderRadius': '5px',
                'border': '2px solid #ffc107',
                'display': 'block',
                'fontSize': '13px'
            }
            display_style = {
                'fontSize': '20px',
                'color': '#f39c12',
                'fontWeight': 'bold',
                'padding': '5px 10px',
                'backgroundColor': '#fff3cd',
                'borderRadius': '5px',
                'display': 'inline-block',
                'marginTop': '5px'
            }
            return warning_text, box_style, display_style

        elif sampling_rate == 100:
            # Optimal - GREEN
            warning_text = html.Div([
                html.H6("✅ OPTIMAL SAMPLING RATE",
                        style={'color': '#27ae60', 'marginBottom': '10px'}),
                html.P([
                    "This is the model's training sampling rate.",
                    html.Br(),
                    "Signal quality is optimal and diagnosis will be most accurate."
                ])
            ])
            box_style = {
                'marginTop': '15px',
                'padding': '12px',
                'backgroundColor': '#d4edda',
                'borderRadius': '5px',
                'border': '2px solid #c3e6cb',
                'display': 'block',
                'fontSize': '13px'
            }
            display_style = {
                'fontSize': '20px',
                'color': '#27ae60',
                'fontWeight': 'bold',
                'padding': '5px 10px',
                'backgroundColor': '#d4edda',
                'borderRadius': '5px',
                'display': 'inline-block',
                'marginTop': '5px'
            }
            return warning_text, box_style, display_style

        else:  # sampling_rate > 100
            # High resolution - BLUE
            warning_text = html.Div([
                html.H6("🔵 HIGH RESOLUTION MODE",
                        style={'color': '#3498db', 'marginBottom': '10px'}),
                html.P([
                    f"Using {sampling_rate}Hz sampling provides higher signal fidelity.",
                    html.Br(),
                    html.B("Note: "),
                    "For diagnosis, the signal will be resampled to 100Hz (model training rate).",
                    html.Br(),
                    "This may result in slightly lower accuracy than native 100Hz."
                ])
            ])
            box_style = {
                'marginTop': '15px',
                'padding': '12px',
                'backgroundColor': '#d1ecf1',
                'borderRadius': '5px',
                'border': '2px solid #bee5eb',
                'display': 'block',
                'fontSize': '13px'
            }
            display_style = {
                'fontSize': '20px',
                'color': '#3498db',
                'fontWeight': 'bold',
                'padding': '5px 10px',
                'backgroundColor': '#d1ecf1',
                'borderRadius': '5px',
                'display': 'inline-block',
                'marginTop': '5px'
            }
            return warning_text, box_style, display_style


    @app.callback(
        Output("ecg-xor-speed-display", "children"),
        Input("ecg-xor-speed", "value")
    )
    def update_xor_speed_display(speed):
        return f"{speed:.1f}x"


    @app.callback(
        [Output("ecg-xor-playing", "data", allow_duplicate=True),
         Output("ecg-xor-play-pause", "children"),
         Output("ecg-xor-play-pause", "color")],
        Input("ecg-xor-play-pause", "n_clicks"),
        State("ecg-xor-playing", "data"),
        prevent_initial_call=True
    )
    def toggle_xor_playback(n_clicks, is_playing):
        new_state = not is_playing
        return (True, "⏸ Pause", "warning") if new_state else (False, "▶ Play", "success")


    @app.callback(
        Output("ecg-xor-current-step", "data"),
        Input("ecg-xor-reset", "n_clicks"),
        prevent_initial_call=True
    )
    def reset_xor_continuous(n_clicks):
        return 0


    # === XOR Mode Controls Visibility ===
    @app.callback(
        [Output('ecg-xor-continuous-controls', 'style'),
         Output('ecg-xor-static-controls', 'style')],
        Input('ecg-xor-mode', 'value')
    )
    def toggle_xor_mode_controls(xor_mode):
        if xor_mode == 'continuous':
            return {'display': 'block'}, {'display': 'none'}
        else:
            return {'display': 'none'}, {'display': 'block'}
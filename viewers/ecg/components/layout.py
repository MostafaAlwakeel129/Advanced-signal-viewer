from dash import dcc, html
from viewers.ecg.config import (
    DEFAULT_SELECTED_CHANNELS,
    DEFAULT_PHASE_SPACE_CHANNEL_1,
    DEFAULT_PHASE_SPACE_CHANNEL_2,
    CONTINUOUS_DEFAULT_WINDOW,
    CONTINUOUS_MIN_WINDOW,
    CONTINUOUS_MAX_WINDOW,
    CONTINUOUS_DEFAULT_SPEED,
    CONTINUOUS_MIN_SPEED,
    CONTINUOUS_MAX_SPEED,
    XOR_CHUNKS_DEFAULT_PERIOD,
    XOR_CHUNKS_MIN_PERIOD,
    XOR_CHUNKS_MAX_PERIOD,
    XOR_CHUNKS_DEFAULT_DURATION,
    POLAR_DEFAULT_WINDOW,
    POLAR_MIN_WINDOW,
    POLAR_MAX_WINDOW,
    AVAILABLE_COLORMAPS,
    DEFAULT_COLORMAP,
    XOR_CONTINUOUS_MAX_SPEED,
    XOR_CONTINUOUS_MIN_SPEED,
    XOR_CONTINUOUS_DEFAULT_SPEED,
    XOR_CONTINUOUS_UPDATE_INTERVAL

)

ECG_LEAD_NAMES = [
    'I', 'II', 'III', 'aVR', 'aVL', 'aVF',
    'V1', 'V2', 'V3', 'V4', 'V5', 'V6'
]


def create_ecg_layout(num_records, num_leads):
    """Create ECG viewer layout with right sidebar"""

    return html.Div([
        # Main container with flexbox
        html.Div([

            # LEFT SIDE - Main visualization area
            html.Div([
                # Header
                html.H2("ECG Signal Viewer",
                        style={
                            'textAlign': 'center',
                            'marginBottom': '20px',
                            'color': '#2c3e50',
                            'fontWeight': 'bold'
                        }),

                # BPM and Diagnosis outputs
                html.Div([
                    html.Div(id="ecg-bpm-output",
                             className="alert alert-success",
                             style={
                                 "fontSize": "16px",
                                 "marginBottom": "10px",
                                 "padding": "10px"
                             }),
                    html.Div(id="ecg-diagnosis-output",
                             className="alert alert-info",
                             style={
                                 "fontSize": "16px",
                                 "marginBottom": "20px",
                                 "padding": "10px"
                             }),

                    html.Div(id="ecg-diagnosis-2d-output", className="alert alert-warning",
                             style={
                                 "fontSize": "16px",
                                 "marginBottom": "10px",
                                 "padding": "10px"
                             }),
                ]),

                # Main graph
                dcc.Graph(
                    id='ecg-graph',
                    config={'displayModeBar': True},
                    style={
                        'height': '70vh',
                        'border': '2px solid #dee2e6',
                        'borderRadius': '8px',
                        'backgroundColor': 'white'
                    }
                ),

                # Secondary graph for polar mode (time domain view)
                html.Div([
                    html.H5("Time Domain View",
                            style={
                                'color': '#2c3e50',
                                'marginTop': '20px',
                                'marginBottom': '10px'
                            }),
                    dcc.Graph(
                        id='ecg-polar-time-graph',
                        config={'displayModeBar': True},
                        style={
                            'height': '25vh',
                            'border': '2px solid #dee2e6',
                            'borderRadius': '8px',
                            'backgroundColor': 'white'
                        }
                    ),
                ], id='ecg-polar-time-view', style={'display': 'none'}),

            ], style={
                'flex': '1',
                'padding': '20px',
                'overflowY': 'auto',
                'backgroundColor': '#f8f9fa'
            }),

            # RIGHT SIDE - Control sidebar
            html.Div([
                html.Div([

                    # === DATA SOURCE SELECTION ===
                    html.Div([
                        html.H5("📁 Data Source",
                                style={
                                    'color': '#2c3e50',
                                    'marginBottom': '15px',
                                    'fontWeight': 'bold'
                                }),

                        dcc.RadioItems(
                            id='ecg-data-source-select',
                            options=[
                                {'label': ' Preloaded Data', 'value': 'preloaded'},
                                {'label': ' Upload File', 'value': 'upload'}
                            ],
                            value='preloaded',
                            labelStyle={
                                'display': 'block',
                                'padding': '8px',
                                'cursor': 'pointer'
                            }
                        ),

                        # Upload component
                        html.Div([
                            dcc.Upload(
                                id='ecg-upload-data',
                                children=html.Div([
                                    '📤 Drag and Drop or ',
                                    html.A('Select File', style={'color': '#007bff'}),
                                    html.Br(),
                                    html.Small([
                                        'Upload 500Hz ECG data (.npz or .zip)',
                                        html.Br(),
                                        'Required: High-resolution (500Hz) signals',
                                        html.Br(),
                                        'Auto-downsamples for viewing and model inference'
                                    ], style={'fontSize': '11px', 'color': '#666'})
                                ]),
                                style={
                                    'width': '100%',
                                    'height': '80px',
                                    'lineHeight': '20px',
                                    'borderWidth': '2px',
                                    'borderStyle': 'dashed',
                                    'borderRadius': '8px',
                                    'textAlign': 'center',
                                    'backgroundColor': '#f8f9fa',
                                    'cursor': 'pointer',
                                    'marginTop': '10px',
                                    'padding': '10px'
                                },
                                multiple=False

                            ),
                            html.Div(id='ecg-upload-status',
                                     style={
                                         'marginTop': '10px',
                                         'fontSize': '12px',
                                         'color': '#666'
                                     })
                        ], id='ecg-upload-container', style={'display': 'none'}),

                    ], style={
                        'padding': '15px',
                        'backgroundColor': 'white',
                        'borderRadius': '8px',
                        'marginBottom': '20px',
                        'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'
                    }),

                    # === RECORD SELECTION ===
                    html.Div([
                        html.H5("Record Selection",
                                style={
                                    'color': '#2c3e50',
                                    'marginBottom': '10px',
                                    'fontWeight': 'bold'
                                }),
                        dcc.Dropdown(
                            id="ecg-record-select",
                            options=[{"label": f"Record {i}", "value": i} for i in range(num_records)],
                            value=None,
                            placeholder="Select a record...",
                            clearable=False,
                            style={'width': '100%'}
                        ),
                    ], style={
                        'padding': '15px',
                        'backgroundColor': 'white',
                        'borderRadius': '8px',
                        'marginBottom': '20px',
                        'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'
                    }),

                    # === SAMPLING RATE CONTROL (NEW) ===
                    html.Div([
                        html.H5("📉 Sampling Rate Control",
                                style={
                                    'color': '#2c3e50',
                                    'marginBottom': '15px',
                                    'fontWeight': 'bold'
                                }),

                        # Current rate display
                        html.Div([
                            html.Label("Current Sampling Rate:", style={'fontWeight': '600'}),
                            html.Br(),
                            html.Span(id="ecg-sampling-rate-display",
                                      children="100 Hz",
                                      style={
                                          'fontSize': '20px',
                                          'color': '#27ae60',
                                          'fontWeight': 'bold',
                                          'padding': '5px 10px',
                                          'backgroundColor': '#d4edda',
                                          'borderRadius': '5px',
                                          'display': 'inline-block',
                                          'marginTop': '5px'
                                      })
                        ], style={'marginBottom': '15px'}),

                        # sampling rate slider
                        html.Label("Target Sampling Rate:",
                                   style={'fontWeight': '600', 'marginBottom': '5px'}),
                        dcc.Slider(
                            id='ecg-sampling-rate-slider',
                            min=25,
                            max=500,
                            step=25,
                            value=100,
                            marks={
                                25: {'label': '25', 'style': {'color': '#e74c3c', 'fontSize': '11px'}},
                                50: {'label': '50', 'style': {'color': '#e67e22', 'fontSize': '11px'}},
                                75: {'label': '75', 'style': {'color': '#f39c12', 'fontSize': '11px'}},
                                100: {'label': '100\n(Model)',
                                      'style': {'color': '#27ae60', 'fontWeight': 'bold', 'fontSize': '11px',
                                                'whiteSpace': 'pre'}},
                                200: {'label': '200', 'style': {'color': '#3498db', 'fontSize': '11px'}},
                                300: {'label': '300', 'style': {'color': '#9b59b6', 'fontSize': '11px'}},
                                400: {'label': '400', 'style': {'color': '#9b59b6', 'fontSize': '11px'}},
                                500: {'label': '500\n(Max)',
                                      'style': {'color': '#2c3e50', 'fontWeight': 'bold', 'fontSize': '11px',
                                                'whiteSpace': 'pre'}}
                            },
                            tooltip={"placement": "bottom", "always_visible": False}
                        ),

                        # Warning/Info box
                        html.Div(id='ecg-aliasing-warning',
                                 style={'marginTop': '15px'}),

                        # Educational collapsible section
                        html.Div([
                            html.Details([
                                html.Summary("ℹ️ What is aliasing?",
                                             style={'cursor': 'pointer', 'fontWeight': '600',
                                                    'color': '#3498db', 'marginTop': '10px'}),
                                html.Div([
                                    html.P([
                                        "ECG signals contain frequencies from 0 to ~40Hz. ",
                                        html.B("Nyquist theorem"), " states you need at least ",
                                        html.B("2× the highest frequency"), " (80Hz minimum) to avoid aliasing."
                                    ], style={'fontSize': '13px'}),
                                    html.Ul([
                                        html.Li([html.B("< 80Hz: "), "Severe aliasing - signal distortion"]),
                                        html.Li([html.B("80-99Hz: "), "Moderate aliasing - some information loss"]),
                                        html.Li([html.B("100Hz: "), "Model training rate (optimal for diagnosis)"]),
                                        html.Li([html.B("> 100Hz: "), "Higher fidelity, but model may underperform"]),
                                    ], style={'fontSize': '12px'}),
                                    html.P([
                                        html.B("Note: "), "When diagnosing at rates ≠ 100Hz, ",
                                        "the signal is automatically resampled to 100Hz for the model."
                                    ], style={'fontSize': '12px', 'fontStyle': 'italic', 'color': '#7f8c8d'})
                                ], style={
                                    'padding': '10px',
                                    'backgroundColor': '#ecf0f1',
                                    'borderRadius': '5px',
                                    'marginTop': '10px'
                                })
                            ])
                        ])
                    ], style={
                        'padding': '15px',
                        'backgroundColor': 'white',
                        'borderRadius': '8px',
                        'marginBottom': '20px',
                        'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'
                    }),

                    # === LEAD SELECTION ===
                    html.Div([
                        html.H5("Lead Selection",
                                style={
                                    'color': '#2c3e50',
                                    'marginBottom': '10px',
                                    'fontWeight': 'bold'
                                }),
                        html.Div([
                            dcc.Checklist(
                                id='ecg-channel-select',
                                options=[
                                    {'label': f' {ECG_LEAD_NAMES[i]}', 'value': i}
                                    for i in range(min(num_leads, 12))
                                ],
                                value=DEFAULT_SELECTED_CHANNELS,
                                labelStyle={
                                    'display': 'inline-block',
                                    'margin': '4px',
                                    'padding': '6px 10px',
                                    'border': '2px solid #3498db',
                                    'borderRadius': '5px',
                                    'cursor': 'pointer',
                                    'backgroundColor': '#ecf0f1',
                                    'fontSize': '12px',
                                    'fontWeight': '500'
                                },
                                inputStyle={
                                    'marginRight': '5px'
                                }
                            )
                        ], style={
                            'maxHeight': '200px',
                            'overflowY': 'auto',
                            'padding': '10px',
                            'backgroundColor': '#f8f9fa',
                            'borderRadius': '5px'
                        })
                    ], style={
                        'padding': '15px',
                        'backgroundColor': 'white',
                        'borderRadius': '8px',
                        'marginBottom': '20px',
                        'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'
                    }),

                    # === VISUALIZATION MODE ===
                    html.Div([
                        html.H5("Visualization Mode",
                                style={
                                    'color': '#2c3e50',
                                    'marginBottom': '10px',
                                    'fontWeight': 'bold'
                                }),
                        dcc.RadioItems(
                            id='ecg-mode-select',
                            options=[
                                {'label': ' Static ', 'value': 'static'},
                                {'label': ' Continuous ', 'value': 'continuous'},
                                {'label': ' XOR ', 'value': 'xor_chunks'},
                                {'label': ' Polar ', 'value': 'polar_new'},
                                {'label': '  Cross Recurrence ', 'value': 'phase_space'},
                            ],
                            value='static',
                            labelStyle={
                                'display': 'block',
                                'padding': '8px 12px',
                                'margin': '5px 0',
                                'border': '2px solid #e0e0e0',
                                'borderRadius': '6px',
                                'cursor': 'pointer',
                                'backgroundColor': '#f8f9fa',
                                'fontSize': '13px'
                            }
                        )
                    ], style={
                        'padding': '15px',
                        'backgroundColor': 'white',
                        'borderRadius': '8px',
                        'marginBottom': '20px',
                        'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'
                    }),

                    # === MODE-SPECIFIC CONTROLS ===

                    # Continuous Controls
                    html.Div([
                        html.H6("⚙️ Continuous Controls",
                                style={'color': '#2c3e50', 'marginBottom': '10px'}),
                        html.Div([
                            html.Button("▶ Play", id="ecg-continuous-play-pause",
                                        className="btn btn-success btn-sm",
                                        style={'width': '48%', 'marginRight': '4%'}),
                            html.Button("⏮ Reset", id="ecg-continuous-reset",
                                        className="btn btn-secondary btn-sm",
                                        style={'width': '48%'}),
                        ], style={'marginBottom': '10px'}),
                        html.Div([
                            html.Button("◀ Pan Left", id="ecg-continuous-pan-left",
                                        className="btn btn-info btn-sm",
                                        style={'width': '48%', 'marginRight': '4%'}),
                            html.Button("Pan Right ▶", id="ecg-continuous-pan-right",
                                        className="btn btn-info btn-sm",
                                        style={'width': '48%'}),
                        ], style={'marginBottom': '15px'}),

                        html.Label(["Speed: ", html.Span(id="ecg-continuous-speed-display",
                                                         style={'color': '#3498db', 'fontWeight': 'bold'})]),
                        dcc.Slider(id='ecg-continuous-speed',
                                   min=CONTINUOUS_MIN_SPEED,
                                   max=CONTINUOUS_MAX_SPEED,
                                   step=0.1,
                                   value=CONTINUOUS_DEFAULT_SPEED,
                                   marks={0.1: '0.1x', 1.0: '1x', 2.0: '2x', 5.0: '5x'}),

                        html.Label(["Zoom: ", html.Span(id="ecg-continuous-zoom-display",
                                                        style={'color': '#3498db', 'fontWeight': 'bold'})],
                                   style={'marginTop': '10px'}),
                        dcc.Slider(id='ecg-continuous-zoom',
                                   min=CONTINUOUS_MIN_WINDOW,
                                   max=CONTINUOUS_MAX_WINDOW,
                                   step=0.5,
                                   value=CONTINUOUS_DEFAULT_WINDOW,
                                   marks={1: '1s', 10: '10s', 30: '30s'}),

                        html.Label(["Position: ", html.Span(id="ecg-continuous-position-display",
                                                            style={'color': '#3498db', 'fontWeight': 'bold'})],
                                   style={'marginTop': '10px'}),
                        dcc.Slider(id='ecg-continuous-position',
                                   min=0, max=100, step=0.1, value=0, marks={}),
                    ], id="ecg-continuous-controls", style={'display': 'none', 'padding': '15px',
                                                            'backgroundColor': 'white', 'borderRadius': '8px',
                                                            'marginBottom': '20px',
                                                            'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'}),
                # XOR Chunks Controls
                html.Div([
                    html.H6("⚙️ XOR Controls",
                            style={'color': '#2c3e50', 'marginBottom': '10px'}),

                    html.Label("Channel:", style={'fontWeight': '600'}),
                    dcc.Dropdown(
                        id="ecg-xor-chunks-channel",
                        options=[{'label': f'Lead {ECG_LEAD_NAMES[i]}', 'value': i}
                                 for i in range(min(num_leads, 12))],
                        value=0
                    ),

                    html.Label("XOR Mode:",
                               style={'fontWeight': '600', 'marginTop': '10px'}),
                    dcc.RadioItems(
                        id='ecg-xor-mode',
                        options=[
                            {'label': ' Static (Custom)', 'value': 'static'},
                            {'label': ' Continuous (10s/2s chunks)', 'value': 'continuous'}
                        ],
                        value='static',
                        inline=False
                    ),

                    # Static XOR Controls (only for static mode)
                    html.Div([
                        html.Label(["Chunk Period: ",
                                    html.Span(id="ecg-xor-chunk-period-display",
                                              style={'color': '#3498db', 'fontWeight': 'bold'})],
                                   style={'marginTop': '10px'}),
                        dcc.Slider(id='ecg-xor-chunk-period',
                                   min=XOR_CHUNKS_MIN_PERIOD,
                                   max=XOR_CHUNKS_MAX_PERIOD,
                                   step=0.1,
                                   value=XOR_CHUNKS_DEFAULT_PERIOD,
                                   marks={0.2: '0.2s', 1: '1s', 3: '3s', 5: '5s'}),

                        html.Label(["Duration: ",
                                    html.Span(id="ecg-xor-duration-display",
                                              style={'color': '#3498db', 'fontWeight': 'bold'})],
                                   style={'marginTop': '10px'}),
                        dcc.Slider(id='ecg-xor-duration',
                                   min=2, max=30, step=1,
                                   value=XOR_CHUNKS_DEFAULT_DURATION,
                                   marks={5: '5s', 10: '10s', 20: '20s', 30: '30s'}),
                    ], id='ecg-xor-static-controls', style={'display': 'block'}),

                    html.Label(["Threshold: ",
                                html.Span(id="ecg-xor-threshold-display",
                                          style={'color': '#3498db', 'fontWeight': 'bold'})],
                               style={'marginTop': '10px'}),
                    dcc.Slider(id='ecg-xor-chunks-threshold',
                               min=0.01, max=0.5, step=0.01, value=0.05,
                               marks={0.01: '0.01', 0.1: '0.1', 0.3: '0.3', 0.5: '0.5'}),

                    # Continuous XOR Controls
                    html.Div([
                        html.Label("Fixed: 10s signal, 2s chunks (5 chunks total)",
                                   style={'marginTop': '15px', 'color': '#666', 'fontSize': '12px',
                                          'fontStyle': 'italic'}),

                        html.Label(["Speed: ",
                                    html.Span(id="ecg-xor-speed-display",
                                              style={'color': '#3498db', 'fontWeight': 'bold'})],
                                   style={'marginTop': '10px'}),
                        dcc.Slider(id='ecg-xor-speed',
                                   min=XOR_CONTINUOUS_MIN_SPEED,
                                   max=XOR_CONTINUOUS_MAX_SPEED,
                                   step=0.1,
                                   value=XOR_CONTINUOUS_DEFAULT_SPEED,
                                   marks={0.1: '0.1x', 1.0: '1x', 2.0: '2x', 5.0: '5x'}),

                        html.Div([
                            html.Button("▶ Play", id="ecg-xor-play-pause",
                                        className="btn btn-success btn-sm",
                                        style={'width': '48%', 'marginRight': '4%', 'marginTop': '10px'}),
                            html.Button("⏮ Reset", id="ecg-xor-reset",
                                        className="btn btn-secondary btn-sm",
                                        style={'width': '48%', 'marginTop': '10px'}),
                        ]),
                    ], id='ecg-xor-continuous-controls', style={'display': 'none'}),

                ], id="ecg-xor-chunks-controls", style={'display': 'none', 'padding': '15px',
                                                        'backgroundColor': 'white', 'borderRadius': '8px',
                                                        'marginBottom': '20px',
                                                        'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'}),

                    # Polar Controls
                    html.Div([
                        html.H6("⚙️ Polar Controls",
                                style={'color': '#2c3e50', 'marginBottom': '10px'}),

                        html.Label("Channel:", style={'fontWeight': '600'}),
                        dcc.Dropdown(
                            id="ecg-polar-channel",
                            options=[{'label': f'Lead {ECG_LEAD_NAMES[i]}', 'value': i}
                                     for i in range(min(num_leads, 12))],
                            value=0
                        ),

                        html.Label(["Window: ",
                                    html.Span(id="ecg-polar-window-display",
                                              style={'color': '#3498db', 'fontWeight': 'bold'})],
                                   style={'marginTop': '10px'}),
                        dcc.Slider(id='ecg-polar-window',
                                   min=POLAR_MIN_WINDOW,
                                   max=POLAR_MAX_WINDOW,
                                   step=0.5,
                                   value=POLAR_DEFAULT_WINDOW,
                                   marks={1: '1s', 5: '5s', 10: '10s', 20: '20s'}),

                        html.Label("Display Mode:",
                                   style={'fontWeight': '600', 'marginTop': '10px'}),
                        dcc.RadioItems(
                            id='ecg-polar-mode',
                            options=[
                                {'label': ' Latest', 'value': 'latest'},
                                {'label': ' Cumulative', 'value': 'cumulative'}
                            ],
                            value='latest',
                            inline=True
                        ),

                        html.Div([
                            html.Button("▶ Play", id="ecg-polar-play-pause",
                                        className="btn btn-success btn-sm",
                                        style={'width': '48%', 'marginRight': '4%', 'marginTop': '10px'}),
                            html.Button("⏮ Reset", id="ecg-polar-reset",
                                        className="btn btn-secondary btn-sm",
                                        style={'width': '48%', 'marginTop': '10px'}),
                        ]),
                    ], id="ecg-polar-controls", style={'display': 'none', 'padding': '15px',
                                                       'backgroundColor': 'white', 'borderRadius': '8px',
                                                       'marginBottom': '20px',
                                                       'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'}),

                    # Phase Space Controls
                    html.Div([
                        html.H6("⚙️ Phase Space Controls",
                                style={'color': '#2c3e50', 'marginBottom': '10px'}),

                        html.Label("X-axis Lead:", style={'fontWeight': '600'}),
                        dcc.Dropdown(
                            id="ecg-phase-space-channel-1",
                            options=[{'label': f'Lead {ECG_LEAD_NAMES[i]}', 'value': i}
                                     for i in range(min(num_leads, 12))],
                            value=DEFAULT_PHASE_SPACE_CHANNEL_1
                        ),

                        html.Label("Y-axis Lead:",
                                   style={'fontWeight': '600', 'marginTop': '10px'}),
                        dcc.Dropdown(
                            id="ecg-phase-space-channel-2",
                            options=[{'label': f'Lead {ECG_LEAD_NAMES[i]}', 'value': i}
                                     for i in range(min(num_leads, 12))],
                            value=DEFAULT_PHASE_SPACE_CHANNEL_2
                        ),

                        html.Label(["Resolution: ",
                                    html.Span(id="ecg-phase-resolution-display",
                                              style={'color': '#3498db', 'fontWeight': 'bold'})],
                                   style={'marginTop': '10px'}),
                        dcc.Slider(id='ecg-phase-space-resolution',
                                   min=0.01, max=0.5, step=0.01, value=0.1,
                                   marks={0.05: '0.05', 0.1: '0.1', 0.3: '0.3', 0.5: '0.5'}),

                        html.Label("Colormap:",
                                   style={'fontWeight': '600', 'marginTop': '10px'}),
                        dcc.Dropdown(
                            id="ecg-colormap-select",
                            options=[{"label": cm, "value": cm} for cm in AVAILABLE_COLORMAPS],
                            value=DEFAULT_COLORMAP
                        ),
                    ], id="ecg-phase-space-controls", style={'display': 'none', 'padding': '15px',
                                                             'backgroundColor': 'white', 'borderRadius': '8px',
                                                             'marginBottom': '20px',
                                                             'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'}),

                    # === DIAGNOSIS BUTTONS ===
                    html.Div([
                        html.Button("🔬 Diagnose (1D Model)",
                                    id="ecg-diagnose-btn",
                                    className="btn btn-primary btn-lg",
                                    style={'width': '100%', 'marginBottom': '10px'}),
                        html.Button("🖼️ Diagnose (2D Model)",
                                    id="ecg-diagnose-2d-btn",
                                    className="btn btn-info btn-lg",
                                    style={'width': '100%'}),
                    ], style={
                        'padding': '15px',
                        'backgroundColor': 'white',
                        'borderRadius': '8px',
                        'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'
                    }),
                ], style={
                    'overflowY': 'auto',
                    'height': '100vh',
                    'padding': '20px'
                })
            ], style={
                'width': '400px',
                'backgroundColor': '#e9ecef',
                'borderLeft': '2px solid #dee2e6',
                'overflowY': 'auto'
            }),

        ], style={
            'display': 'flex',
            'height': '100vh',
            'overflow': 'hidden'
        }),

        # Hidden components
        dcc.Interval(id='ecg-interval', interval=1000, n_intervals=0, disabled=True),
        dcc.Store(id='ecg-continuous-playing', data=False),
        dcc.Store(id='ecg-polar-playing', data=False),
        dcc.Store(id='ecg-signal-length', data=0),
        dcc.Store(id='ecg-polar-cumulative-data', data=[]),
        dcc.Store(id='ecg-polar-position', data=0),
        html.Button("Pause", id="ecg-play-pause", style={"display": "none"}),
        dcc.Store(id='ecg-xor-playing', data=False),
        dcc.Store(id='ecg-xor-current-step', data=0),
        dcc.Store(id='ecg-xor-cumulative-data', data={'reference_chunk': [], 'surviving_mask': []}),
        dcc.Store(id='ecg-current-fs', data=100),
    ])
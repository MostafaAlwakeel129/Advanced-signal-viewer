import dash_bootstrap_components as dbc
from dash import dcc, html

def app_layout_2():
    return dbc.Container([
        # Stores for holding data in the browser's memory
        dcc.Store(id='hs-store-original-audio'),
        dcc.Store(id='hs-store-aliased-audio'),
        dcc.Store(id='hs-store-anti-aliased-audio'),

        # Main content wrapper with inline styles
        html.Div([
            # Hero Header
            dbc.Row([
                dbc.Col([
                    html.Div([
                        html.H1([
                            html.Span("🎵 ", style={'fontSize': '48px', 'marginRight': '12px'}),
                            "Audio Aliasing & AI Analysis"
                        ], className="text-center", style={
                            'background': 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                            'backgroundClip': 'text',
                            'WebkitBackgroundClip': 'text',
                            'WebkitTextFillColor': 'transparent',
                            'fontWeight': '800',
                            'fontSize': '48px',
                            'marginBottom': '16px',
                            'fontFamily': 'Inter, system-ui, -apple-system, sans-serif'
                        }),
                        html.P(
                            "Explore audio signal processing, aliasing effects, and AI-powered gender recognition",
                            className="text-center",
                            style={
                                'color': '#718096', 
                                'fontSize': '18px', 
                                'fontWeight': '500',
                                'fontFamily': 'Inter, system-ui, -apple-system, sans-serif'
                            }
                        )
                    ])
                ], width=12),
            ], className="mb-5"),

            # Section 1: Upload
            dbc.Row([
                dbc.Col([
                    html.H3("Step 1: Upload Audio", style={
                        'position': 'relative',
                        'paddingLeft': '20px',
                        'marginBottom': '24px',
                        'fontWeight': '700',
                        'color': '#1a202c',
                        'fontFamily': 'Inter, system-ui, -apple-system, sans-serif',
                        'borderLeft': '6px solid #667eea',
                        'paddingLeft': '16px'
                    }),
                    dcc.Upload(
                        id='hs-upload-audio',
                        children=html.Div([
                            html.Div("📁", style={'fontSize': '48px', 'marginBottom': '16px'}),
                            html.Div(['Drag and Drop or ', html.A('Select an Audio File', style={'color': '#667eea', 'fontWeight': '600'})],
                                    style={'fontSize': '18px', 'fontWeight': '500', 'color': '#4a5568'})
                        ]),
                        style={
                            'border': '3px dashed #cbd5e0',
                            'borderRadius': '16px',
                            'padding': '60px 20px',
                            'textAlign': 'center',
                            'cursor': 'pointer',
                            'background': 'linear-gradient(135deg, #f7fafc 0%, #edf2f7 100%)',
                            'transition': 'all 0.3s ease'
                        },
                        multiple=False
                    ),
                    html.Div([
                        html.P(id='hs-original-filename', className="text-center mt-3",
                               style={'fontSize': '16px', 'fontWeight': '600', 'color': '#667eea'})
                    ]),
                ], md=12),
            ], className="mb-5"),

            html.Div(style={
                'height': '2px',
                'background': 'linear-gradient(90deg, transparent, #e2e8f0, transparent)',
                'margin': '40px 0'
            }),

            # Section 2: Audio Players
            dbc.Row([
                dbc.Col([
                    html.H3("Step 2: Listen & Compare", style={
                        'borderLeft': '6px solid #667eea',
                        'paddingLeft': '16px',
                        'marginBottom': '24px',
                        'fontWeight': '700',
                        'color': '#1a202c',
                        'fontFamily': 'Inter, system-ui, -apple-system, sans-serif'
                    }),
                ], width=12)
            ], className="mb-4"),
            
            dbc.Row([
                dbc.Col([
                    html.Div([
                        html.Label("✅ Original Audio", style={
                            'fontWeight': '600',
                            'fontSize': '14px',
                            'textTransform': 'uppercase',
                            'letterSpacing': '0.5px',
                            'marginBottom': '12px',
                            'display': 'block',
                            'color': '#48bb78'
                        }),
                        html.Audio(id='hs-original-audio-player', controls=True, style={'width': '100%', 'borderRadius': '12px'}),
                        html.P("Unmodified high-quality audio", 
                               className="text-muted small mt-2", 
                               style={'textAlign': 'center'})
                    ], style={
                        'background': 'linear-gradient(135deg, #ffffff 0%, #f7fafc 100%)',
                        'borderRadius': '16px',
                        'padding': '24px',
                        'boxShadow': '0 4px 12px rgba(0, 0, 0, 0.08)',
                        'border': '1px solid #e2e8f0',
                        'height': '100%',
                        'transition': 'all 0.3s ease'
                    }),
                ], md=4),
                dbc.Col([
                    html.Div([
                        html.Label("⚠️ Aliased Audio", style={
                            'fontWeight': '600',
                            'fontSize': '14px',
                            'textTransform': 'uppercase',
                            'letterSpacing': '0.5px',
                            'marginBottom': '12px',
                            'display': 'block',
                            'color': '#f56565'
                        }),
                        html.Audio(id='hs-aliased-audio-player', controls=True, style={'width': '100%', 'borderRadius': '12px'}),
                        html.P("Degraded by downsampling", 
                               className="text-muted small mt-2", 
                               style={'textAlign': 'center'})
                    ], style={
                        'background': 'linear-gradient(135deg, #ffffff 0%, #f7fafc 100%)',
                        'borderRadius': '16px',
                        'padding': '24px',
                        'boxShadow': '0 4px 12px rgba(0, 0, 0, 0.08)',
                        'border': '1px solid #e2e8f0',
                        'height': '100%',
                        'transition': 'all 0.3s ease'
                    }),
                ], md=4),
                dbc.Col([
                    html.Div([
                        html.Label("🔧 Restored Audio", style={
                            'fontWeight': '600',
                            'fontSize': '14px',
                            'textTransform': 'uppercase',
                            'letterSpacing': '0.5px',
                            'marginBottom': '12px',
                            'display': 'block',
                            'color': '#4299e1'
                        }),
                        html.Audio(id='hs-anti-aliased-audio-player', controls=True, style={'width': '100%', 'borderRadius': '12px'}),
                        html.P("AI-restored audio quality", 
                               className="text-muted small mt-2", 
                               style={'textAlign': 'center'})
                    ], style={
                        'background': 'linear-gradient(135deg, #ffffff 0%, #f7fafc 100%)',
                        'borderRadius': '16px',
                        'padding': '24px',
                        'boxShadow': '0 4px 12px rgba(0, 0, 0, 0.08)',
                        'border': '1px solid #e2e8f0',
                        'height': '100%',
                        'transition': 'all 0.3s ease'
                    }),
                ], md=4)
            ], className="mb-5"),

            html.Div(style={
                'height': '2px',
                'background': 'linear-gradient(90deg, transparent, #e2e8f0, transparent)',
                'margin': '40px 0'
            }),

            # Section 3: Aliasing Control
            dbc.Row([
                dbc.Col([
                    html.Div([
                        html.H3("Step 3: Apply Aliasing Effect", style={
                            'borderLeft': '6px solid #667eea',
                            'paddingLeft': '16px',
                            'marginBottom': '24px',
                            'fontWeight': '700',
                            'color': '#1a202c',
                            'fontFamily': 'Inter, system-ui, -apple-system, sans-serif'
                        }),
                        html.Label("Downsample (Aliasing) Factor:", 
                                   htmlFor="hs-downsample-slider",
                                   style={'fontWeight': '600', 'fontSize': '16px', 'color': '#2d3748'}),
                        dcc.Slider(
                            id='hs-downsample-slider',
                            min=2,
                            max=16,
                            step=1,
                            value=4,
                            marks={i: {'label': str(i), 'style': {'fontSize': '14px', 'fontWeight': '600'}} 
                                   for i in range(2, 17, 2)},
                            tooltip={"placement": "bottom", "always_visible": True}
                        ),
                        html.Div([
                            html.P(id='hs-aliasing-info', style={
                                'background': 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                                'color': 'white',
                                'padding': '8px 16px',
                                'borderRadius': '20px',
                                'fontSize': '14px',
                                'fontWeight': '600',
                                'display': 'inline-block',
                                'marginTop': '8px'
                            }),
                        ], style={'textAlign': 'center'})
                    ], style={
                        'background': 'linear-gradient(135deg, #f7fafc 0%, #edf2f7 100%)',
                        'padding': '32px',
                        'borderRadius': '16px',
                        'boxShadow': '0 4px 12px rgba(0, 0, 0, 0.08)'
                    })
                ], md=12)
            ], className="mb-5"),

            html.Div(style={
                'height': '2px',
                'background': 'linear-gradient(90deg, transparent, #e2e8f0, transparent)',
                'margin': '40px 0'
            }),

            # Section 4: AI Model Buttons
            dbc.Row([
                dbc.Col([
                    html.H3("Step 4: Run AI Models", style={
                        'borderLeft': '6px solid #667eea',
                        'paddingLeft': '16px',
                        'marginBottom': '24px',
                        'fontWeight': '700',
                        'color': '#1a202c',
                        'fontFamily': 'Inter, system-ui, -apple-system, sans-serif'
                    }),
                ], width=12)
            ], className="mb-4"),
            
            dbc.Row([
                dbc.Col([
                    html.Div([
                        dbc.Button(
                            [html.Span("🎤 "), "Predict Gender (Original)"],
                            id='hs-predict-original-button',
                            n_clicks=0,
                            size="lg",
                            style={
                                'width': '100%',
                                'marginBottom': '12px',
                                'borderRadius': '12px',
                                'padding': '16px 24px',
                                'fontWeight': '600',
                                'fontSize': '16px',
                                'border': 'none',
                                'background': 'linear-gradient(135deg, #48bb78 0%, #38a169 100%)',
                                'color': 'white',
                                'boxShadow': '0 4px 12px rgba(72, 187, 120, 0.3)'
                            }
                        ),
                        html.P("Test AI on clean audio", 
                               className="text-center text-muted small",
                               style={'fontWeight': '500'})
                    ])
                ], md=4),
                dbc.Col([
                    html.Div([
                        dbc.Button(
                            [html.Span("🎤 "), "Predict Gender (Aliased)"],
                            id='hs-predict-aliased-button',
                            n_clicks=0,
                            size="lg",
                            style={
                                'width': '100%',
                                'marginBottom': '12px',
                                'borderRadius': '12px',
                                'padding': '16px 24px',
                                'fontWeight': '600',
                                'fontSize': '16px',
                                'border': 'none',
                                'background': 'linear-gradient(135deg, #f56565 0%, #e53e3e 100%)',
                                'color': 'white',
                                'boxShadow': '0 4px 12px rgba(245, 101, 101, 0.3)'
                            }
                        ),
                        html.P("Test AI on degraded audio", 
                               className="text-center text-muted small",
                               style={'fontWeight': '500'})
                    ])
                ], md=4),
                dbc.Col([
                    html.Div([
                        dbc.Button(
                            [html.Span("🔧 "), "Apply Anti-Aliasing"],
                            id='hs-run-antialiasing-button',
                            n_clicks=0,
                            size="lg",
                            style={
                                'width': '100%',
                                'marginBottom': '12px',
                                'borderRadius': '12px',
                                'padding': '16px 24px',
                                'fontWeight': '600',
                                'fontSize': '16px',
                                'border': 'none',
                                'background': 'linear-gradient(135deg, #ed8936 0%, #dd6b20 100%)',
                                'color': 'white',
                                'boxShadow': '0 4px 12px rgba(237, 137, 54, 0.3)'
                            }
                        ),
                        html.P("Restore quality with CNN", 
                               className="text-center text-muted small",
                               style={'fontWeight': '500'})
                    ])
                ], md=4),
            ], className="mb-5"),

            html.Div(style={
                'height': '2px',
                'background': 'linear-gradient(90deg, transparent, #e2e8f0, transparent)',
                'margin': '40px 0'
            }),

            # Section 5: Visualizations
            dbc.Row([
                dbc.Col([
                    html.H3("Step 5: Signal Analysis", style={
                        'borderLeft': '6px solid #667eea',
                        'paddingLeft': '16px',
                        'marginBottom': '24px',
                        'fontWeight': '700',
                        'color': '#1a202c',
                        'fontFamily': 'Inter, system-ui, -apple-system, sans-serif'
                    }),
                ], width=12)
            ], className="mb-4"),
            
            dbc.Row([
                dbc.Col([
                    html.Div([
                        dcc.Graph(id='hs-waveform-graph')
                    ], style={
                        'background': 'white',
                        'padding': '24px',
                        'borderRadius': '16px',
                        'boxShadow': '0 4px 12px rgba(0, 0, 0, 0.08)'
                    })
                ], md=6),
                dbc.Col([
                    html.Div([
                        dcc.Graph(id='hs-spectrogram-graph')
                    ], style={
                        'background': 'white',
                        'padding': '24px',
                        'borderRadius': '16px',
                        'boxShadow': '0 4px 12px rgba(0, 0, 0, 0.08)'
                    })
                ], md=6)
            ], className="mb-4"),
            
            dbc.Row([
                dbc.Col([
                    html.Div([
                        dcc.Graph(id='hs-pitch-contour-graph')
                    ], style={
                        'background': 'white',
                        'padding': '24px',
                        'borderRadius': '16px',
                        'boxShadow': '0 4px 12px rgba(0, 0, 0, 0.08)'
                    })
                ], md=12)
            ], className="mb-5"),

            html.Div(style={
                'height': '2px',
                'background': 'linear-gradient(90deg, transparent, #e2e8f0, transparent)',
                'margin': '40px 0'
            }),

            # Section 6: Model Predictions
            dbc.Row([
                dbc.Col([
                    html.H3("Step 6: AI Predictions", style={
                        'borderLeft': '6px solid #667eea',
                        'paddingLeft': '16px',
                        'marginBottom': '24px',
                        'fontWeight': '700',
                        'color': '#1a202c',
                        'fontFamily': 'Inter, system-ui, -apple-system, sans-serif'
                    }),
                ], width=12)
            ], className="mb-4"),
            
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("✅ Original Audio", style={
                            'background': 'linear-gradient(135deg, #48bb78 0%, #38a169 100%)',
                            'color': 'white',
                            'fontWeight': '700',
                            'fontSize': '16px',
                            'textTransform': 'uppercase',
                            'letterSpacing': '0.5px'
                        }),
                        dbc.CardBody(dcc.Loading(
                            html.Div(id='hs-model-output-original', children=[
                                html.P("Click 'Predict Gender (Original)' to test", 
                                       className="text-muted text-center",
                                       style={'padding': '20px'})
                            ]),
                            type="circle",
                            color="#48bb78"
                        ))
                    ], style={
                        'borderRadius': '16px',
                        'overflow': 'hidden',
                        'boxShadow': '0 8px 24px rgba(72, 187, 120, 0.2)',
                        'border': 'none'
                    })
                ], md=4),
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("⚠️ Aliased Audio", style={
                            'background': 'linear-gradient(135deg, #f56565 0%, #e53e3e 100%)',
                            'color': 'white',
                            'fontWeight': '700',
                            'fontSize': '16px',
                            'textTransform': 'uppercase',
                            'letterSpacing': '0.5px'
                        }),
                        dbc.CardBody(dcc.Loading(
                            html.Div(id='hs-model-output-aliased', children=[
                                html.P("Click 'Predict Gender (Aliased)' to test", 
                                       className="text-muted text-center",
                                       style={'padding': '20px'})
                            ]),
                            type="circle",
                            color="#f56565"
                        ))
                    ], style={
                        'borderRadius': '16px',
                        'overflow': 'hidden',
                        'boxShadow': '0 8px 24px rgba(245, 101, 101, 0.2)',
                        'border': 'none'
                    })
                ], md=4),
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("🔧 Restored Audio", style={
                            'background': 'linear-gradient(135deg, #4299e1 0%, #3182ce 100%)',
                            'color': 'white',
                            'fontWeight': '700',
                            'fontSize': '16px',
                            'textTransform': 'uppercase',
                            'letterSpacing': '0.5px'
                        }),
                        dbc.CardBody(dcc.Loading(
                            html.Div(id='hs-model-output-anti-aliased', children=[
                                html.P("Apply anti-aliasing first, then predict", 
                                       className="text-muted text-center",
                                       style={'padding': '20px'})
                            ]),
                            type="circle",
                            color="#4299e1"
                        ))
                    ], style={
                        'borderRadius': '16px',
                        'overflow': 'hidden',
                        'boxShadow': '0 8px 24px rgba(66, 153, 225, 0.2)',
                        'border': 'none'
                    })
                ], md=4)
            ], className="mb-5")
        ], style={
            'background': 'rgba(255, 255, 255, 0.95)',
            'borderRadius': '24px',
            'padding': '40px',
            'marginTop': '30px',
            'marginBottom': '30px',
            'boxShadow': '0 20px 60px rgba(0, 0, 0, 0.3)'
        })
    ], fluid=True, style={
        'padding': '0 20px',
        'background': 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
        'minHeight': '100vh',
        'fontFamily': 'Inter, system-ui, -apple-system, sans-serif'
    })
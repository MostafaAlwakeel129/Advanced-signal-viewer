import dash
from dash import dcc, html, Input, Output, State, ctx
import dash_bootstrap_components as dbc

PALETTE = {
    "background": "#f5f7fb",
    "card_bg": "#ffffff",
    "primary": "#ff6f61",     # sunset coral
    "secondary": "#f7b801",   # golden amber
    "success": "#2a9d8f",     # deep teal
    "accent": "#4361ee",      # electric blue
    "lavender": "#b5179e",    # bold magenta
    "info": "#577590",
    "text_dark": "#1e1f20",
    "muted": "#5f6368"
}

SECTION_BOX_STYLE = {
    "backgroundColor": "#ffffff",
    "borderRadius": "16px",
    "padding": "18px",
    "boxShadow": "0 8px 18px rgba(23,43,77,0.08)",
    "border": "1px solid rgba(23,43,77,0.08)"
}

RESULT_BOX_STYLE = {
    "backgroundColor": "#f5f7fb",
    "borderRadius": "12px",
    "padding": "12px",
    "border": "1px solid rgba(23,43,77,0.08)",
    "minHeight": "52px"
}

def SAR_app_layout():
    return dbc.Container([
        # Centered title card with bold color
        dbc.Row([
            dbc.Col(
                dbc.Card([
                    dbc.CardBody([
                        html.H2(
                            "Drone-SAR Command Center",
                            className="mb-2 text-center",
                            style={"color": "#ffffff", "fontWeight": "700"}
                        ),
                        html.P(
                            "Assess quake impact, decode aerial audio, and inspect SAR imagery in one decisive interface.",
                            className="mb-0 text-center",
                            style={"color": "#ffffff", "fontSize": "17px"}
                        )
                    ], className="py-3 px-4")
                ], className="shadow border-0 text-center",
                    style={
                        "borderRadius": "18px",
                        "background": "linear-gradient(135deg, #ff6f61 0%, #f7b801 60%, #4361ee 100%)"
                    }),
                lg={"size": 8, "offset": 2},
                xs=12
            )
        ], className="mt-4 mb-4"),

        # Full-width audio intelligence card
        dbc.Row([
            dbc.Col(
                dbc.Card([
                    dbc.CardHeader(
                        html.Div([
                            html.Span("🎧"),
                            html.Span(" Audio Intelligence Deck", className="ms-2 fw-semibold")
                        ], style={"color": PALETTE["success"], "fontSize": "19px"}),
                        className="border-0 bg-transparent py-2"
                    ),
                    dbc.CardBody([
                        html.P(
                            "Determine drone or bird signatures, monitor spectral features, and explore aliasing with real-time resampling.",
                            style={"color": PALETTE["text_dark"], "fontWeight": "600"}
                        ),
                        dbc.Row([
                            # Left column: original audio workflow
                            dbc.Col([
                                html.Div([
                                    html.H5("Original Signal", style={"color": PALETTE["text_dark"], "fontWeight": "700"}),
                                    dcc.Upload(
                                        id="upload-audio",
                                        children=html.Div([
                                            html.Span("🔊 Drag & Drop or "),
                                            html.A("Select Audio File", style={"color": PALETTE["success"], "fontWeight": "600"})
                                        ]),
                                        style={
                                            "width": "100%",
                                            "height": "80px",
                                            "lineHeight": "80px",
                                            "borderWidth": "2px",
                                            "borderStyle": "dashed",
                                            "borderRadius": "12px",
                                            "textAlign": "center",
                                            "margin": "10px 0",
                                            "backgroundColor": "#e2f5f0",
                                            "borderColor": PALETTE["success"],
                                            "color": PALETTE["text_dark"]
                                        },
                                        accept=".wav,.mp3"
                                    ),
                                    html.Div(
                                        id="audio-player-div",
                                        children=[],
                                        style={
                                            "padding": "12px",
                                            "backgroundColor": "#e2f5f0",
                                            "borderRadius": "12px",
                                            "border": f"1px solid {PALETTE['success']}45",
                                            "marginTop": "16px",
                                            "marginBottom": "18px"
                                        }
                                    ),
                                    dcc.Graph(id="original-waveform", style={"height": "250px"}),
                                    html.Div(id="audio-result", style=RESULT_BOX_STYLE, className="mt-2")
                                ], style=SECTION_BOX_STYLE)
                            ], lg=6, xs=12),

                            # Right column: downsampling and classification
                            dbc.Col([
                                html.Div([
                                    html.H5("Downsampling Lab", style={"color": PALETTE["text_dark"], "fontWeight": "700"}),
                                    html.Div([
                                        dbc.Label(
                                            "Resample target (Hz)",
                                            className="mb-2",
                                            style={"fontWeight": "700", "color": PALETTE["text_dark"]}
                                        ),
                                        dcc.Slider(
                                            id="sampling-slider",
                                            min=1000,
                                            max=44100,
                                            step=1000,
                                            value=44100,
                                            marks={
                                                1000: "1k",
                                                11000: "11k",
                                                22000: "22k",
                                                33000: "33k",
                                                44100: "44.1k"
                                            },
                                            tooltip={"placement": "bottom", "always_visible": True}
                                        )
                                    ], className="mb-3"),
                                    html.Div(
                                        id="downsampled-audio-player",
                                        children=[],
                                        style={
                                            "padding": "12px",
                                            "backgroundColor": "#fff4d6",
                                            "borderRadius": "12px",
                                            "border": f"1px solid {PALETTE['secondary']}45",
                                            "marginBottom": "18px"
                                        }
                                    ),
                                    dcc.Graph(id="downsampled-waveform", style={"height": "250px"}),
                                    dbc.Button(
                                        "🎯 Classify Downsampled Audio",
                                        id="classify-downsampled-btn",
                                        color="danger",
                                        className="w-100 mt-3",
                                        size="sm",
                                        style={
                                            "backgroundColor": PALETTE["lavender"],
                                            "borderColor": PALETTE["lavender"],
                                            "fontWeight": "600",
                                            "letterSpacing": "0.4px"
                                        }
                                    ),
                                    html.Div(id="downsampled-audio-result", style=RESULT_BOX_STYLE, className="mt-3")
                                ], style=SECTION_BOX_STYLE)
                            ], lg=6, xs=12)
                        ], className="g-4"),
                        dcc.Store(id="audio-store")
                    ])
                ], className="shadow-sm border-0",
                    style={
                        "borderLeft": f"6px solid {PALETTE['success']}",
                        "borderRadius": "20px",
                        "background": "linear-gradient(180deg, rgba(42,157,143,0.15) 0%, rgba(255,255,255,0.98) 100%)",
                        "padding": "18px 22px"
                    }),
                width=12,
                className="mb-5"
            )
        ]),

        # SAR analysis row: earthquake + TIFF
        dbc.Row([
            # Earthquake detection card
            dbc.Col(
                dbc.Card([
                    dbc.CardHeader(
                        html.Div([
                            html.Span("🛰️"),
                            html.Span(" SAR Earthquake Damage", className="ms-2 fw-semibold")
                        ], style={"color": PALETTE["secondary"], "fontSize": "19px"}),
                        className="border-0 bg-transparent py-2"
                    ),
                    dbc.CardBody([
                        html.P(
                            "Upload Sentinel-1 stack (.npy) to compare pre/post-event signatures.",
                            style={"color": PALETTE["text_dark"], "fontWeight": "600"}
                        ),
                        html.P(
                            "Channel order: [pre_VV, pre_VH, post_VV, post_VH]",
                            className="small mb-3",
                            style={"color": PALETTE["muted"]}
                        ),
                        dcc.Upload(
                            id="upload-sar",
                            children=html.Div([
                                html.Span("🖼️ Drag & Drop or "),
                                html.A("Select SAR Image (.npy)", style={"color": PALETTE["secondary"], "fontWeight": "600"})
                            ]),
                            style={
                                "width": "100%",
                                "height": "80px",
                                "lineHeight": "80px",
                                "borderWidth": "2px",
                                "borderStyle": "dashed",
                                "borderRadius": "12px",
                                "textAlign": "center",
                                "margin": "10px 0",
                                "backgroundColor": "#fff1d6",
                                "borderColor": PALETTE["secondary"],
                                "color": PALETTE["text_dark"]
                            },
                            accept=".npy"
                        ),
                        html.Div(id="sar-result", className="mt-3")
                    ])
                ], className="shadow-sm border-0 h-100",
                    style={
                        "borderLeft": f"6px solid {PALETTE['secondary']}",
                        "borderRadius": "20px",
                        "background": "linear-gradient(180deg, rgba(247,184,1,0.18) 0%, rgba(255,255,255,0.95) 100%)",
                        "padding": "18px 22px"
                    }),
                lg=6, xs=12,
                className="mb-4"
            ),

            # SAR TIFF analysis card (kept last when stacked)
            dbc.Col(
                dbc.Card([
                    dbc.CardHeader(
                        html.Div([
                            html.Span("📡"),
                            html.Span(" SAR Signal Studio", className="ms-2 fw-semibold"),
                            dbc.Badge("GeoTIFF", color="primary", text_color="dark", className="ms-2")
                        ], style={"color": PALETTE["accent"], "fontSize": "19px"}),
                        className="border-0 bg-transparent py-2"
                    ),
                    dbc.CardBody([
                        html.P(
                            "Load VV (required) and VH (optional) layers to inspect intensity, coherence, and texture metrics.",
                            style={"color": PALETTE["text_dark"], "fontWeight": "600"}
                        ),
                        dcc.Upload(
                            id="upload-vv",
                            children=html.Div(["📄 Select VV TIFF"], style={"fontWeight": "700"}),
                            style={
                                "width": "100%",
                                "height": "64px",
                                "lineHeight": "64px",
                                "borderWidth": "1px",
                                "borderStyle": "dashed",
                                "borderRadius": "12px",
                                "textAlign": "center",
                                "margin": "10px 0",
                                "backgroundColor": "#e3e9fb",
                                "borderColor": PALETTE["accent"],
                                "color": PALETTE["text_dark"]
                            },
                            accept=".tif,.tiff"
                        ),
                        html.Div(id="vv-status", className="small", style={"color": PALETTE["muted"]}),
                        dcc.Upload(
                            id="upload-vh",
                            children=html.Div(["📄 Select VH TIFF (Optional)"], style={"fontWeight": "700"}),
                            style={
                                "width": "100%",
                                "height": "64px",
                                "lineHeight": "64px",
                                "borderWidth": "1px",
                                "borderStyle": "dashed",
                                "borderRadius": "12px",
                                "textAlign": "center",
                                "margin": "10px 0",
                                "backgroundColor": "#e3e9fb",
                                "borderColor": PALETTE["accent"],
                                "color": PALETTE["text_dark"]
                            },
                            accept=".tif,.tiff"
                        ),
                        html.Div(id="vh-status", className="small", style={"color": PALETTE["muted"]}),
                        dbc.Button(
                            "Analyze SAR Layers",
                            id="analyze-tiff-btn",
                            color="primary",
                            className="mt-3 w-100",
                            size="sm",
                            disabled=True,
                            style={
                                "backgroundColor": PALETTE["accent"],
                                "borderColor": PALETTE["accent"],
                                "fontWeight": "600",
                                "letterSpacing": "0.4px"
                            }
                        )
                    ])
                ], className="shadow-sm border-0 h-100",
                    style={
                        "borderLeft": f"6px solid {PALETTE['accent']}",
                        "borderRadius": "20px",
                        "background": "linear-gradient(180deg, rgba(67,97,238,0.18) 0%, rgba(255,255,255,0.95) 100%)",
                        "padding": "18px 22px"
                    }),
                lg=6, xs=12,
                className="mb-4 order-lg-last"
            )
        ], className="g-4"),

        # Result console
        dbc.Row([
            dbc.Col(
                html.Div(id="tiff-result"),
                lg={"size": 10, "offset": 1},
                xs=12,
                className="pb-4"
            )
        ]),

        dcc.Store(id="vv-store"),
        dcc.Store(id="vh-store"),
    ], fluid=True,
        style={
            "background": f"linear-gradient(120deg, {PALETTE['background']} 0%, #ffffff 100%)",
            "minHeight": "100vh",
            "paddingBottom": "40px",
            "paddingLeft": "12px",
            "paddingRight": "12px"
        })

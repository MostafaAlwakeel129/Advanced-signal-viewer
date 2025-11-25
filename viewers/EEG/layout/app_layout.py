import os

os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'
from dash import dcc, html
from viewers.EEG.Data_helper import *
from viewers.EEG.visualize_utils import *

# Path (change on your device)
Path = 'viewers/EEG/'

# -------- Load Configs --------
with open(f"{Path}config/config.yaml", "r") as f:
    config = yaml.safe_load(f)

#Constants-------------------
AVAILABLE_COLORMAPS = config['AVAILABLE_COLORMAPS']
DEFAULT_COLORMAP = config['DEFAULT_COLORMAP']
#-----------------------------

# Enhanced CSS styles with modern design
custom_styles = {
    'container': {
        'maxWidth': '1400px',
        'margin': '0 auto',
        'padding': '24px',
        'fontFamily': '"Segoe UI", Tahoma, Geneva, Verdana, sans-serif',
        'backgroundColor': '#f0f2f5',
        'minHeight': '100vh',
    },
    'header': {
        'textAlign': 'center',
        'color': '#1a1a1a',
        'fontSize': '2.8em',
        'fontWeight': '700',
        'marginBottom': '8px',
        'letterSpacing': '-0.5px',
    },
    'subtitle': {
        'textAlign': 'center',
        'color': '#666',
        'fontSize': '1.1em',
        'marginBottom': '30px',
        'fontWeight': '400',
    },
    'uploadCard': {
        'width': '100%',
        'height': '140px',
        'lineHeight': '140px',
        'borderWidth': '2px',
        'borderStyle': 'dashed',
        'borderColor': '#3498db',
        'borderRadius': '12px',
        'textAlign': 'center',
        'margin': '0 0 30px 0',
        'backgroundColor': '#ffffff',
        'cursor': 'pointer',
        'transition': 'all 0.3s ease',
        'boxShadow': '0 2px 8px rgba(0,0,0,0.05)',
    },
    'uploadText': {
        'color': '#2c3e50',
        'fontSize': '1.1em',
        'fontWeight': '500',
    },
    'link': {
        'color': '#3498db',
        'textDecoration': 'none',
        'fontWeight': '600',
        'borderBottom': '2px solid #3498db',
    },
    'outputCard': {
        'marginTop': '20px',
        'padding': '20px',
        'backgroundColor': '#ffffff',
        'borderRadius': '12px',
        'boxShadow': '0 2px 8px rgba(0,0,0,0.1)',
        'color': '#2c3e50',
        'fontSize': '1em',
        'borderLeft': '4px solid #3498db',
    },
    'card': {
        'backgroundColor': '#ffffff',
        'borderRadius': '12px',
        'padding': '24px',
        'marginBottom': '20px',
        'boxShadow': '0 2px 8px rgba(0,0,0,0.08)',
        'border': '1px solid #e8ecf1',
    },
    'sectionTitle': {
        'fontSize': '1.6em',
        'fontWeight': '600',
        'color': '#1a1a1a',
        'marginBottom': '20px',
        'paddingBottom': '12px',
        'borderBottom': '3px solid #3498db',
    },
    'controlGrid': {
        'display': 'grid',
        'gridTemplateColumns': 'repeat(auto-fit, minmax(250px, 1fr))',
        'gap': '16px',
        'marginBottom': '20px',
    },
    'controlItem': {
        'display': 'flex',
        'flexDirection': 'column',
        'gap': '8px',
    },
    'label': {
        'fontWeight': '600',
        'color': '#2c3e50',
        'fontSize': '0.95em',
        'textTransform': 'uppercase',
        'letterSpacing': '0.5px',
    },
    'button': {
        'padding': '10px 20px',
        'backgroundColor': '#3498db',
        'color': '#ffffff',
        'border': 'none',
        'borderRadius': '8px',
        'fontWeight': '600',
        'cursor': 'pointer',
        'transition': 'all 0.3s ease',
        'fontSize': '0.95em',
        'marginRight': '8px',
    },
    'buttonGroup': {
        'display': 'flex',
        'gap': '8px',
        'marginTop': '20px',
    },
    'tabs': {
        'backgroundColor': '#ffffff',
        'borderRadius': '12px',
        'overflow': 'hidden',
        'boxShadow': '0 2px 8px rgba(0,0,0,0.08)',
    }
}


# layout
def app_layout():
    return html.Div([
        # Header Section
        html.Div([
            html.H1("🧠 EEG Signal Viewer", style=custom_styles['header']),
            html.P("Dynamic Analysis & Visualization Platform", style=custom_styles['subtitle']),
        ], style={'marginBottom': '30px'}),

        # File Upload Section
        html.Div([
            dcc.Upload(
                id='upload-data',
                children=html.Div([
                    html.Div('📁 ', style={'fontSize': '2.5em', 'marginBottom': '8px'}),
                    'Drag and Drop or ',
                    html.A('Select ZIP File', style=custom_styles['link']),
                    html.Div('(Contains .edf file)', style={'fontSize': '0.85em', 'color': '#999', 'marginTop': '8px'})
                ], style={**custom_styles['uploadText'], 'lineHeight': 'normal'}),
                multiple=False,
                accept='.zip',
                style=custom_styles['uploadCard']
            ),

            # Renamed output-message to upload-output-message, set display to none
            html.Div(id='upload-output-message', style={**custom_styles['outputCard'], 'display': 'none'}),
            
            # Added diagnose-button, set display to none
            html.Button('🩺 Diagnose Signal', id='diagnose-button', n_clicks=0, style={**custom_styles['button'], 'marginTop': '10px', 'width': '100%', 'display': 'none'}),

            # Renamed loading and output-message, set display to none
            dcc.Loading(
                id="loading-diagnosis",
                type="circle",
                children=html.Div(id='diagnosis-output-message', style={**custom_styles['outputCard'], 'marginTop': '10px', 'display': 'none'}),
            ),
        ]),

        # Main Content Tabs
        dcc.Tabs(
            id='main-tabs',
            value='summary',
            children=[
                # Summary Tab
                dcc.Tab(
                    label='📊 Summary',
                    value='summary',
                    children=html.Div([
                        html.Div(style={'height': '20px'}),
                        dcc.Graph(id="summary-plot"),
                    ], style=custom_styles['card']),
                    selected_style={
                        'borderTop': '4px solid #3498db',
                        'backgroundColor': '#ffffff',
                        'color': '#3498db',
                    }
                ),

                # Continuous Viewer Tab
                dcc.Tab(
                    label='📈 Continuous Signal',
                    value='continuous',
                    children=html.Div([
                        html.Div(style={'height': '20px'}),
                        html.H3("Continuous Signal Viewer", style=custom_styles['sectionTitle']),
                        
                        # Control Panel
                        html.Div([
                            html.Div([
                                html.Label("Channel", style=custom_styles['label']),
                                dcc.Dropdown(
                                    id="continuous-channel",
                                    options=[{"label": ch, "value": i} for i, ch in enumerate(CH_LABELS)],
                                    value=0,
                                    clearable=False,
                                    style={'width': '100%'}
                                ),
                            ], style=custom_styles['controlItem']),

                            html.Div([
                                html.Label("Window Start (s)", style=custom_styles['label']),
                                dcc.Slider(
                                    id="window-start",
                                    value=0,
                                    min=0,
                                    max=1000,
                                    step=1,
                                    marks={0: '0', 50: '50', 300: '300', 500: '500'}
                                ),
                            ], style=custom_styles['controlItem']),

                            html.Div([
                                html.Label("Window Length (s)", style=custom_styles['label']),
                                dcc.Slider(
                                    id="window-length",
                                    value=10,
                                    min=1,
                                    max=60,
                                    step=1,
                                    marks={1: '1', 10: '10', 25: '25', 40: '40', 55: '55'}
                                ),
                            ], style=custom_styles['controlItem']),

                            html.Div([
                                html.Label("Playback Speed", style=custom_styles['label']),
                                dcc.Slider(
                                    id="playback-speed",
                                    min=0.5,
                                    max=5,
                                    value=1,
                                    marks={0.5: '0.5x', 1: '1x', 2: '2x', 3: '3x', 5: '5x'},
                                    step=0.5,
                                ),
                            ], style=custom_styles['controlItem']),
                            
                            html.Div([
                                html.Label("Sampling Rate", style=custom_styles['label']),
                                dcc.Slider(
                                    id="sampling-rate",
                                    min=0,
                                    max=256,
                                    value=256,
                                    marks={
                                        1: '',
                                        2: '2',
                                        4: '',
                                        8: '',
                                        16: '16',
                                        32: '32',
                                        64: '64',
                                        128: '128',
                                        256: '256'
                                    },
                                    step=None,
                                )
                            ],style=custom_styles['controlItem']),
                        
                        ], style={**custom_styles['controlGrid'], 'marginBottom': '20px'}),

                        # Playback Buttons
                        html.Div([
                            html.Button('▶️ Play', id='play-button', n_clicks=0, style=custom_styles['button']),
                            html.Button('⏹️ Stop', id='stop-button', n_clicks=0, style={**custom_styles['button'], 'backgroundColor': '#e74c3c'}),
                        ], style=custom_styles['buttonGroup']),

                        html.Div(style={'height': '20px'}),
                        dcc.Graph(id="continuous-viewer"),
                        dcc.Interval(id='interval-component', interval=1000, disabled=True),
                    ], style=custom_styles['card']),
                ),

                # Segment Viewer Tab
                dcc.Tab(
                    label='🔍 Segment Analysis',
                    value='segment',
                    children=html.Div([
                        html.Div(style={'height': '20px'}),
                        html.H3("Segment Viewer", style=custom_styles['sectionTitle']),
                        
                        # Segment Controls
                        html.Div([
                            html.Div([
                                html.Label("Select Segment", style=custom_styles['label']),
                                dcc.Dropdown(
                                    id="segment-dropdown",
                                    options=[],
                                    value=0,
                                    clearable=False,
                                ),
                            ], style=custom_styles['controlItem']),

                            html.Div([
                                html.Label("Select Channel", style=custom_styles['label']),
                                dcc.Dropdown(
                                    id="channel-dropdown",
                                    options=[{"label": ch, "value": i} for i, ch in enumerate(CH_LABELS)],
                                    value=0,
                                    clearable=False,
                                ),
                            ], style=custom_styles['controlItem']),
                        ], style={**custom_styles['controlGrid'], 'gridTemplateColumns': 'repeat(2, 1fr)', 'marginBottom': '20px'}),

                        html.Div(style={'height': '20px'}),
                        dcc.Graph(id="segment-plots"),
                    ], style=custom_styles['card']),
                ),

                # CRP Tab
                dcc.Tab(
                    label='🔄 Cross Recurrence',
                    value='crp',
                    children=html.Div([
                        html.Div(style={'height': '20px'}),
                        html.H3("Cross Recurrence Analysis (Entire Signal)", style=custom_styles['sectionTitle']),
                        
                        # CRP Controls
                        html.Div([
                            html.Div([
                                html.Label("Select Channel 1", style=custom_styles['label']),
                                dcc.Dropdown(
                                    id="channel-1-dropdown",
                                    options=[{"label": ch, "value": i} for i, ch in enumerate(CH_LABELS)],
                                    value=0,
                                    clearable=False
                                ),
                            ], style=custom_styles['controlItem']),

                            html.Div([
                                html.Label("Select Channel 2", style=custom_styles['label']),
                                dcc.Dropdown(
                                    id="channel-2-dropdown",
                                    options=[{"label": ch, "value": i} for i, ch in enumerate(CH_LABELS)],
                                    value=1,
                                    clearable=False
                                ),
                            ], style=custom_styles['controlItem']),
                            
                            html.Div([
                                html.Label("Colormap", style=custom_styles['label']),
                                dcc.Dropdown(
                                    id="ecg-colormap-select",
                                    options=[{"label": cm, "value": cm} for cm in AVAILABLE_COLORMAPS],
                                    value=DEFAULT_COLORMAP
                                ),
                            ], style=custom_styles['controlItem']),
                        ], style={**custom_styles['controlGrid'], 'gridTemplateColumns': 'repeat(3, 1fr)', 'marginBottom': '20px'}),

                        html.Div(style={'height': '20px'}),
                        dcc.Graph(id="crp-plot"),
                    ], style=custom_styles['card']),
                ),

                # XOR Graph Tab
                dcc.Tab(
                    label='⚡ XOR Graph Analysis',
                    value='xor',
                    children=html.Div([
                        html.Div(style={'height': '20px'}),
                        html.H3("Continuous XOR Graph Analysis", style=custom_styles['sectionTitle']),
                        
                        # XOR Controls
                        html.Div([
                            html.Div([
                                html.Label("Channel", style=custom_styles['label']),
                                dcc.Dropdown(
                                    id="xor-channel",
                                    options=[{"label": ch, "value": i} for i, ch in enumerate(CH_LABELS)],
                                    value=0,
                                    clearable=False
                                ),
                            ], style=custom_styles['controlItem']),
                            
                            html.Div([
                                html.Label("XOR Threshold (μV)", style=custom_styles['label']),
                                dcc.Slider(
                                    id="xor-threshold",
                                    value=20,
                                    min=1,
                                    max=200,
                                    step=1,
                                    marks={1: '1', 20: '20', 50: '50', 100: '100', 200: '200'}
                                ),
                            ], style=custom_styles['controlItem']),
                            
                            html.Div([
                                html.Label("Animation Speed", style=custom_styles['label']),
                                dcc.Slider(
                                    id="xor-speed",
                                    min=0.5,
                                    max=5,
                                    value=1,
                                    marks={0.5: '0.5x', 1: '1x', 2: '2x', 3: '3x', 5: '5x'},
                                    step=0.5,
                                ),
                            ], style=custom_styles['controlItem']),
                        ], style={**custom_styles['controlGrid'], 'gridTemplateColumns': 'repeat(3, 1fr)', 'marginBottom': '20px'}),

                        # XOR Playback Buttons
                        html.Div([
                            html.Button('▶️ Play XOR', id='xor-play-button', n_clicks=0, style=custom_styles['button']),
                            html.Button('⏸️ Pause', id='xor-pause-button', n_clicks=0, style={**custom_styles['button'], 'backgroundColor': '#f39c12'}),
                        ], style=custom_styles['buttonGroup']),

                        html.Div(style={'height': '20px'}),
                        dcc.Graph(id="xor-graph"),
                        dcc.Interval(id='xor-interval-component', interval=1000, disabled=True),
                    ], style=custom_styles['card']),
                ),
            ],
            style=custom_styles['tabs'],
            parent_style={'marginTop': '20px'},
        ),

        # Store components
        dcc.Store(id="data-loaded", data=False),
        dcc.Store(id="diagnosis-complete", data=False), # Added this store
        dcc.Store(id="playback-state", data={'playing': False, 'current_time': 0}),
        dcc.Store(id="xor-playback-state", data={'playing': False, 'current_segment': 0}),
        dcc.Store(id="signal-duration", data=0),
        dcc.Store(id="max-segments", data=0),

    ], style=custom_styles['container'])
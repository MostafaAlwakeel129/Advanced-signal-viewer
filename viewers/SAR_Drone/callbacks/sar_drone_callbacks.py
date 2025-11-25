import numpy as np
import base64
import io
import os
import librosa
import librosa.display
import plotly.graph_objs as go
from scipy.signal import resample
import soundfile as sf
import dash_bootstrap_components as dbc
from dash import Input, Output, State, html, ctx

from viewers.SAR_Drone.models.earthquake_predictor import predict_damage
from viewers.SAR_Drone.models.audio_classifier import classify_audio
from viewers.SAR_Drone.models.sar_analyzer import analyze_sar_file

# Helper Functions
def generate_waveform_fig(audio, sr, title='Waveform'):
    """Generate Plotly waveform figure."""
    duration = len(audio) / sr
    time_array = np.linspace(0, duration, num=len(audio))
    fig = go.Figure(data=go.Scatter(x=time_array, y=audio, mode='lines', line=dict(color='#1f77b4', width=2)))
    fig.update_layout(
        title=title,
        xaxis_title="Time (s)",
        yaxis_title="Amplitude",
        margin=dict(l=10, r=10, t=30, b=10),
        plot_bgcolor='rgba(240, 240, 240, 0.5)',
        hovermode='x unified'
    )
    return fig


def encode_audio_to_base64(audio, sr):
    """Encode numpy audio array into base64 WAV format."""
    memfile = io.BytesIO()
    sf.write(memfile, audio, sr, format='WAV')
    memfile.seek(0)
    encoded = base64.b64encode(memfile.read()).decode('utf-8')
    return "data:audio/wav;base64," + encoded


def resample_audio(audio, original_sr, target_sr):
    """Resample audio to target_sr if lower than original_sr."""
    if target_sr >= original_sr:
        return audio
    duration = len(audio) / original_sr
    new_length = int(duration * target_sr)
    return resample(audio, new_length)


def decode_contents(contents):
    """Safely decode base64 contents from Dash upload."""
    if ',' in contents:
        _, content_string = contents.split(',', 1)  # Split only on first comma
    else:
        content_string = contents
    return base64.b64decode(content_string)


def create_empty_waveform(height=300):
    """Reusable empty figure for waveform plots."""
    fig = go.Figure()
    fig.update_layout(
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        plot_bgcolor="rgba(0,0,0,0)",
        height=height
    )
    return fig


def classify_and_encode_audio(file_path, mime_type="audio/wav"):
    """Classify audio and return result, player, waveform, and stored data."""
    y, sr = librosa.load(file_path, sr=22050, mono=True)
    result = classify_audio(file_path)
    waveform_fig = generate_waveform_fig(y, sr, title="Original Waveform")

    with open(file_path, "rb") as f:
        b64_audio = base64.b64encode(f.read()).decode()
    audio_src = f"data:{mime_type};base64,{b64_audio}"
    audio_player = html.Audio(src=audio_src, controls=True, id="audio-player", style={"width": "100%"})

    store_data = {'audio': y.tolist(), 'sr': sr}

    alert = dbc.Alert(f"Classification Result: {result}", color="success")
    return alert, [audio_player], waveform_fig, store_data


def register_SAR_drone_callback(app):

    # SAR Damage Prediction
    @app.callback(
        Output('sar-result', 'children'),
        Input('upload-sar', 'contents'),
        State('upload-sar', 'filename')
    )
    def classify_sar(contents, filename):
        if contents is None:
            return html.Div("No file uploaded", className="text-muted")
        try:
            decoded = decode_contents(contents)
            sar_data = np.load(io.BytesIO(decoded))
            result = predict_damage(sar_data)
            return dbc.Alert(f"Result: {result}", color="info")
        except Exception as e:
            return dbc.Alert(f"❌ Error: {e}", color="danger")


    # Audio Classification & Playback
    @app.callback(
        [Output('audio-result', 'children'),
         Output('audio-player-div', 'children'),
         Output('original-waveform', 'figure'),
         Output('audio-store', 'data')],
        Input('upload-audio', 'contents'),
        State('upload-audio', 'filename')
    )
    def classify_audio_file(contents, filename):
        if contents is None:
            return (
                html.Div("No file uploaded", className="text-muted"),
                [],
                create_empty_waveform(),
                None
            )

        temp_path = f"temp_{filename}"
        mime = "audio/wav" if filename.lower().endswith(".wav") else "audio/mpeg"
        try:
            decoded = decode_contents(contents)
            with open(temp_path, "wb") as f:
                f.write(decoded)

            return classify_and_encode_audio(temp_path, mime)

        except Exception as e:
            return (
                dbc.Alert(f"❌ Error during audio processing: {e}", color="danger"),
                [],
                create_empty_waveform(),
                None
            )
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

    # Downsample Audio (Waveform & Player)
    @app.callback(
        [Output('downsampled-audio-player', 'children'),
         Output('downsampled-waveform', 'figure')],
        [Input('sampling-slider', 'value'),
         Input('audio-store', 'data')],
        prevent_initial_call=True
    )
    def update_downsampled_audio(target_sr, store_data):
        if store_data is None:
            return None, create_empty_waveform()

        audio = np.array(store_data['audio'])
        orig_sr = store_data['sr']
        downsampled_audio = resample_audio(audio, orig_sr, target_sr)

        waveform_fig = generate_waveform_fig(
            downsampled_audio, target_sr, title="Downsampled Waveform"
        )
        playback_src = encode_audio_to_base64(downsampled_audio, target_sr)
        audio_player = html.Audio(
            src=playback_src,
            controls=True,
            id="downsampled-player",
            style={"width": "100%"}
        )

        return audio_player, waveform_fig

    # Classify Downsampled Audio
    @app.callback(
        Output('downsampled-audio-result', 'children'),
        [Input('classify-downsampled-btn', 'n_clicks'),
         Input('sampling-slider', 'value'),
         Input('audio-store', 'data')],
        prevent_initial_call=True
    )
    def manage_downsampled_class(n_clicks, target_sr, store_data):
        if ctx.triggered_id != 'classify-downsampled-btn' or store_data is None:
            return ""

        temp_down_path = "temp_down.wav"
        try:
            audio = np.array(store_data['audio'])
            orig_sr = store_data['sr']
            down_audio = resample_audio(audio, orig_sr, target_sr)
            sf.write(temp_down_path, down_audio, target_sr)

            result = classify_audio(temp_down_path)

            return dbc.Alert([
                html.Strong(f"Classification Result: {result}"),
                html.Br(),
                html.Small(f"Sampling Rate: {target_sr} Hz")
            ], color="success")

        except Exception as e:
            return dbc.Alert(f"❌ Error classifying downsampled audio: {e}", color="danger")
        finally:
            if os.path.exists(temp_down_path):
                os.remove(temp_down_path)

    # SAR TIFF Callbacks
    def save_tiff(contents, filename, channel_name):
        if contents is None:
            return "", None
        try:
            decoded = decode_contents(contents)
            os.makedirs("temp_tiff", exist_ok=True)
            path = os.path.join("temp_tiff", filename)
            with open(path, 'wb') as f:
                f.write(decoded)
            return f"✓ {filename}", path
        except Exception as e:
            return f"❌ Error saving {channel_name}: {e}", None

    @app.callback(
        [Output('vv-status', 'children'),
         Output('vv-store', 'data'),
         Output('analyze-tiff-btn', 'disabled')],
        Input('upload-vv', 'contents'),
        State('upload-vv', 'filename')
    )
    def save_vv(contents, filename):
        msg, path = save_tiff(contents, filename, "VV")
        return msg, path, path is None

    @app.callback(
        [Output('vh-status', 'children'),
         Output('vh-store', 'data')],
        Input('upload-vh', 'contents'),
        State('upload-vh', 'filename')
    )
    def save_vh(contents, filename):
        return save_tiff(contents, filename, "VH")

    @app.callback(
        Output('tiff-result', 'children'),
        Input('analyze-tiff-btn', 'n_clicks'),
        [State('vv-store', 'data'),
         State('vh-store', 'data')],
        prevent_initial_call=True
    )
    def analyze_tiff(n_clicks, vv_path, vh_path):
        if not vv_path or not vh_path:
            return dbc.Alert("❌ Both VV and VH files are required.", color="warning")
        try:
            results = analyze_sar_file(vv_path, vh_path)
            return html.Div([
                dbc.Card([
                    dbc.CardHeader("📊 SAR Analysis Results"),
                    dbc.CardBody([
                        html.H6("Statistics:"),
                        html.Ul([html.Li(f"{k}: {v}") for k, v in results['statistics'].items()]),
                        html.Hr(),
                        html.Img(src=f"data:image/png;base64,{results['image1']}", style={'width': '100%'}),
                        html.Br(),
                        html.Img(src=f"data:image/png;base64,{results['image2']}", style={'width': '100%'})
                    ])
                ])
            ])
        except Exception as e:
            return dbc.Alert(f"❌ Error analyzing SAR: {e}", color="danger")

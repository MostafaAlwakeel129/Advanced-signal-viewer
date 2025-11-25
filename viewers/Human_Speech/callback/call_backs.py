from dash import Input, Output, State, html, dcc, no_update
from dash.exceptions import PreventUpdate
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
import librosa
import base64
import io
import soundfile as sf

from viewers.Human_Speech.model.model_loader import predict_gender, predict_anti_alias
from viewers.Human_Speech.model.feature_extraction import get_pitch_contour


# --- Helper Functions ---

def parse_audio(contents, filename):
    """Decodes the base64 string from dcc.Upload."""
    content_type, content_string = contents.split(',')
    decoded = base64.b64decode(content_string)

    # Use soundfile to read from in-memory buffer
    try:
        audio_data, sr = sf.read(io.BytesIO(decoded))
    except Exception as e:
        print(f"Error reading {filename} with soundfile: {e}. Trying librosa...")
        # Fallback to librosa (might be slower for mp3)
        audio_data, sr = librosa.load(io.BytesIO(decoded), sr=None, mono=True)

    # Ensure mono
    if audio_data.ndim > 1:
        audio_data = audio_data.mean(axis=1)

    return audio_data, sr


def audio_to_src(audio_data, sr):
    """Converts numpy array back to a base64 string for html.Audio."""
    with io.BytesIO() as buf:
        sf.write(buf, audio_data, sr, format='wav')
        buf.seek(0)
        encoded_audio = base64.b64encode(buf.read()).decode()
        return f"data:audio/wav;base64,{encoded_audio}"


# --- Callbacks ---
def sound_app_callbacks(app):

    @app.callback(
        [Output('hs-store-original-audio', 'data'),
        Output('hs-original-audio-player', 'src'),
        Output('hs-original-filename', 'children')],
        Input('hs-upload-audio', 'contents'),
        State('hs-upload-audio', 'filename'),
        prevent_initial_call=True
    )
    def upload_audio(contents, filename):
        """Handles audio file upload, stores data, and updates player."""
        if contents is None:
            raise PreventUpdate

        audio_data, sr = parse_audio(contents, filename)
        src = audio_to_src(audio_data, sr)
        store_data = {'data': audio_data.tolist(), 'sr': sr, 'filename': filename}

        return store_data, src, f"✓ Loaded: {filename} (Sample Rate: {sr} Hz)"


    @app.callback(
        [Output('hs-store-aliased-audio', 'data'),
        Output('hs-aliased-audio-player', 'src'),
        Output('hs-aliasing-info', 'children')],
        [Input('hs-store-original-audio', 'data'),
        Input('hs-downsample-slider', 'value')],
        prevent_initial_call=True
    )
    def create_aliased_audio(original_store, downsample_factor):
        """Creates aliased audio using HARD DECIMATION (same as training notebook)."""
        if original_store is None:
            raise PreventUpdate

        original_data = np.array(original_store['data'])
        original_sr = original_store['sr']

        # Apply aliasing EXACTLY as in notebook:
        # 1. Decimate: take every nth sample
        decimated = original_data[::downsample_factor]
        
        # 2. Upsample by repeating samples (creates aliasing)
        aliased_data = np.repeat(decimated, downsample_factor)
        
        # 3. Ensure same length as original
        if len(aliased_data) < len(original_data):
            aliased_data = np.pad(aliased_data, (0, len(original_data) - len(aliased_data)), mode='edge')
        else:
            aliased_data = aliased_data[:len(original_data)]
        
        # Keep SAME sample rate (aliasing artifacts are in the signal, not the SR)
        aliased_sr = original_sr

        src = audio_to_src(aliased_data, aliased_sr)
        store_data = {'data': aliased_data.tolist(), 'sr': aliased_sr}

        info_text = f"Aliased: Decimation factor ×{downsample_factor} (SR stays {original_sr}Hz)"

        return store_data, src, info_text


    @app.callback(
        [Output('hs-waveform-graph', 'figure'),
        Output('hs-spectrogram-graph', 'figure'),
        Output('hs-pitch-contour-graph', 'figure')],
        [Input('hs-store-original-audio', 'data'),
        Input('hs-store-aliased-audio', 'data')],
        prevent_initial_call=True
    )
    def update_graphs(original_store, aliased_store):
        """Updates all visualization graphs based on stored audio data."""
        if original_store is None:
            empty_fig = go.Figure(layout={'title': 'Upload Audio to View'})
            return empty_fig, empty_fig, empty_fig

        # 1. Original Audio Data
        orig_data = np.array(original_store['data'])
        orig_sr = original_store['sr']
        time_orig = np.linspace(0, len(orig_data) / orig_sr, num=len(orig_data))

        try:
            spec_orig = np.abs(librosa.stft(orig_data))
            t_orig_pitch, f0_orig = get_pitch_contour(orig_data, orig_sr)
        except Exception as e:
            print(f"Error processing original audio: {e}")
            spec_orig = np.array([[]])
            t_orig_pitch, f0_orig = np.array([]), np.array([])

        # 2. Aliased Audio Data
        if aliased_store:
            alias_data = np.array(aliased_store['data'])
            alias_sr = aliased_store['sr']
            time_alias = np.linspace(0, len(alias_data) / alias_sr, num=len(alias_data))

            try:
                spec_alias = np.abs(librosa.stft(alias_data))
                t_alias_pitch, f0_alias = get_pitch_contour(alias_data, alias_sr)
            except Exception as e:
                print(f"Error processing aliased audio: {e}")
                spec_alias = np.array([[]])
                t_alias_pitch, f0_alias = np.array([]), np.array([])
        else:
            # Create empty plots if no aliased data yet
            alias_data, alias_sr, time_alias = np.array([]), orig_sr, np.array([])
            spec_alias = np.array([[]])
            t_alias_pitch, f0_alias = np.array([]), np.array([])

        # --- Create Figures ---

        # Waveform Figure
        fig_wave = make_subplots(rows=2, cols=1, subplot_titles=("Original Waveform", "Aliased Waveform"))
        fig_wave.add_trace(go.Scatter(x=time_orig, y=orig_data, name="Original", line=dict(color='green')), row=1, col=1)
        fig_wave.add_trace(go.Scatter(x=time_alias, y=alias_data, name="Aliased", line=dict(color='red')), row=2, col=1)
        fig_wave.update_layout(title="Amplitude vs. Time", height=500)
        fig_wave.update_xaxes(title_text="Time (s)", row=2, col=1)
        fig_wave.update_yaxes(title_text="Amplitude", row=1, col=1)
        fig_wave.update_yaxes(title_text="Amplitude", row=2, col=1)

        # Spectrogram Figure
        fig_spec = make_subplots(rows=2, cols=1, subplot_titles=("Original Spectrogram", "Aliased Spectrogram"))

        if spec_orig.size > 0:
            fig_spec.add_trace(go.Heatmap(
                z=librosa.amplitude_to_db(spec_orig, ref=np.max),
                colorscale='Viridis',
                name="Original"
            ), row=1, col=1)

        if spec_alias.size > 0:
            fig_spec.add_trace(go.Heatmap(
                z=librosa.amplitude_to_db(spec_alias, ref=np.max),
                colorscale='Viridis',
                name="Aliased"
            ), row=2, col=1)

        fig_spec.update_layout(title="Spectrogram", height=500)

        # Pitch Contour Figure
        fig_pitch = make_subplots(rows=2, cols=1, subplot_titles=("Original Pitch", "Aliased Pitch"))

        if len(f0_orig) > 0:
            fig_pitch.add_trace(go.Scatter(x=t_orig_pitch, y=f0_orig, name="Original", line=dict(color='green')), row=1,
                                col=1)

        if len(f0_alias) > 0:
            fig_pitch.add_trace(go.Scatter(x=t_alias_pitch, y=f0_alias, name="Aliased", line=dict(color='red')), row=2,
                                col=1)

        fig_pitch.update_layout(title="Pitch Contour (f0)", height=500)
        fig_pitch.update_yaxes(title_text="Frequency (Hz)", row=1, col=1)
        fig_pitch.update_yaxes(title_text="Frequency (Hz)", row=2, col=1)
        fig_pitch.update_xaxes(title_text="Time (s)", row=2, col=1)

        return fig_wave, fig_spec, fig_pitch


    @app.callback(
        Output('hs-model-output-original', 'children'),
        Input('hs-predict-original-button', 'n_clicks'),
        State('hs-store-original-audio', 'data'),
        prevent_initial_call=True
    )
    def predict_original(n_clicks, original_store):
        """Predicts gender on original audio."""
        if n_clicks == 0 or not original_store:
            raise PreventUpdate

        original_data = np.array(original_store['data'])
        original_sr = original_store['sr']

        label, confidence = predict_gender(original_data, original_sr)

        return [
            html.H5(f"Predicted: {label}", className="mb-2"),
            html.P(f"Confidence: {confidence * 100:.2f}%", className="text-muted"),
            html.Hr(),
            html.Small(f"Sample Rate: {original_sr} Hz", className="text-muted")
        ]


    @app.callback(
        Output('hs-model-output-aliased', 'children'),
        Input('hs-predict-aliased-button', 'n_clicks'),
        State('hs-store-aliased-audio', 'data'),
        prevent_initial_call=True
    )
    def predict_aliased(n_clicks, aliased_store):
        """Predicts gender on aliased audio."""
        if n_clicks == 0 or not aliased_store:
            raise PreventUpdate

        aliased_data = np.array(aliased_store['data'])
        aliased_sr = aliased_store['sr']

        label, confidence = predict_gender(aliased_data, aliased_sr)

        return [
            html.H5(f"Predicted: {label}", className="mb-2"),
            html.P(f"Confidence: {confidence * 100:.2f}%", className="text-muted"),
            html.Hr(),
            html.Small(f"Sample Rate: {aliased_sr} Hz (Degraded)", className="text-muted")
        ]


    @app.callback(
        [Output('hs-store-anti-aliased-audio', 'data'),
        Output('hs-anti-aliased-audio-player', 'src'),
        Output('hs-model-output-anti-aliased', 'children')],
        Input('hs-run-antialiasing-button', 'n_clicks'),
        State('hs-store-aliased-audio', 'data'),
        prevent_initial_call=True
    )
    def run_antialiasing(n_clicks, aliased_store):
        """Applies CNN-based anti-aliasing and predicts gender on restored audio."""
        if n_clicks == 0 or not aliased_store:
            raise PreventUpdate

        try:
            aliased_data = np.array(aliased_store['data'])
            aliased_sr = aliased_store['sr']
            
            print(f"🔊 Input to anti-aliasing: {len(aliased_data)} samples at {aliased_sr}Hz")

            # Apply CNN anti-aliasing model
            aa_data, aa_sr = predict_anti_alias(aliased_data, aliased_sr)
            
            print(f"🔊 Output from anti-aliasing: {len(aa_data)} samples at {aa_sr}Hz")

            # Create audio player source
            src = audio_to_src(aa_data, aa_sr)

            # Store anti-aliased audio
            aa_store = {'data': aa_data.tolist(), 'sr': aa_sr}

            # Predict gender on anti-aliased audio
            label, confidence = predict_gender(aa_data, aa_sr)

            output = [
                html.H5(f"Predicted: {label}", className="mb-2"),
                html.P(f"Confidence: {confidence * 100:.2f}%", className="text-muted"),
                html.Hr(),
                html.Small(f"Sample Rate: {aa_sr} Hz (After CNN Restoration)", className="text-muted"),
                html.Br(),
                html.Small("✅ Anti-aliasing completed using trained CNN model", className="text-success")
            ]

            return aa_store, src, output
            
        except Exception as e:
            print(f"❌ Error in anti-aliasing callback: {e}")
            import traceback
            traceback.print_exc()
            
            # Return error message
            error_output = [
                html.H5("⚠️ Error", className="mb-2 text-danger"),
                html.P(f"Failed to apply anti-aliasing: {str(e)}", className="text-muted"),
                html.Hr(),
                html.Small("Check console for details", className="text-danger")
            ]
            return no_update, no_update, error_output
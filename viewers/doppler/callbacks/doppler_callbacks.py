import dash
from dash import dcc, html, Input, Output, State
import dash_bootstrap_components as dbc
import h5py
import numpy as np
import base64
import io
import re
from scipy.io import wavfile
from scipy import signal
from werkzeug.utils import secure_filename
import plotly.graph_objs as go
import math
import time
from viewers.doppler.layout.doppler_layout import *


# =============================================================================
# CONSTANTS
# =============================================================================

SOUND_SPEED = 343.0  # m/s
DISPLAY_HZ = 25
START_X = -200.0
END_X = 200.0
OBSERVER_X = 0.0
TOTAL_DISTANCE = END_X - START_X

H5_FILENAME = 'viewers/doppler/speed_estimations_NN_1000-200-50-10-1_reg1e-3_lossMSE.h5'

VEHICLE_NAME_MAP = {
    "CitroenC4Picasso": "CitroenC4Picasso",
    "Mazda3": "Mazda3",
    "MercedesAMG550": "MercedesAMG550",
    "NissanQashqai": "NissanQashqai",
    "OpelInsignia": "OpelInsignia",
    "Peugeot3008": "Peugeot3008",
    "Peugeot307": "Peugeot307",
    "RenaultCaptur": "RenaultCaptur",
    "RenaultScenic": "RenaultScenic",
    "VWPassat": "VWPassat"
}


# =============================================================================
# DATA LOADING
# =============================================================================

try:
    hf = h5py.File(H5_FILENAME, 'r')
except:
    hf = None


# =============================================================================
# AUDIO GENERATION FUNCTIONS
# =============================================================================

def generate_doppler_audio(source_freq, speed_ms, lateral_offset, sample_rate=44100):
    """
    Generate stereo audio with continuously varying frequency and spatial positioning 
    based on Doppler effect. Sound moves from left to right as car passes.
    
    Parameters:
    - source_freq: Source frequency in Hz
    - speed_ms: Speed in m/s
    - lateral_offset: Lateral distance from road in meters
    - sample_rate: Audio sample rate
    
    Returns:
    - audio_data: numpy array of stereo audio samples (N, 2)
    - freq_profile: array of frequencies over time
    - time_array: array of time points
    """
    # Calculate trip duration
    if speed_ms <= 0:
        speed_ms = 0.01  # Prevent division by zero
    
    trip_duration = TOTAL_DISTANCE / speed_ms
    
    # Generate time array
    num_samples = int(trip_duration * sample_rate)
    time_array = np.linspace(0, trip_duration, num_samples)
    
    # Calculate car position at each sample
    car_positions = START_X + speed_ms * time_array
    
    # Calculate observed frequency and spatial parameters at each position
    freq_profile = np.zeros(num_samples)
    pan_profile = np.zeros(num_samples)  # -1 (left) to +1 (right)
    distance_profile = np.zeros(num_samples)
    
    for i, car_x in enumerate(car_positions):
        f_obs, _, r = compute_observed_freq(
            source_freq, speed_ms, car_x, OBSERVER_X, lateral_offset
        )
        freq_profile[i] = f_obs
        distance_profile[i] = r
        
        # Calculate stereo panning based on car position
        pan_profile[i] = (car_x - OBSERVER_X) / (TOTAL_DISTANCE / 2)
        pan_profile[i] = np.clip(pan_profile[i], -1, 1)
    
    # Normalize distance for amplitude calculation
    min_distance = np.min(distance_profile)
    max_distance = np.max(distance_profile)
    
    # Generate audio with varying frequency using phase accumulation
    phase = 0
    audio_mono = np.zeros(num_samples)
    
    for i in range(num_samples):
        inst_freq = freq_profile[i]
        audio_mono[i] = np.sin(phase)
        phase += 2 * np.pi * inst_freq / sample_rate
        if phase > 2 * np.pi * 1000:
            phase = phase % (2 * np.pi)
    
    # Apply distance-based amplitude envelope
    amplitude_profile = np.zeros(num_samples)
    for i in range(num_samples):
        norm_dist = (distance_profile[i] - min_distance) / max(max_distance - min_distance, 1)
        amplitude_profile[i] = 1.0 - 0.6 * norm_dist
    
    audio_mono = audio_mono * amplitude_profile
    
    # Create stereo audio with panning
    audio_stereo = np.zeros((num_samples, 2))
    
    for i in range(num_samples):
        pan = pan_profile[i]
        pan_angle = (pan + 1) * np.pi / 4
        left_gain = np.cos(pan_angle)
        right_gain = np.sin(pan_angle)
        
        audio_stereo[i, 0] = audio_mono[i] * left_gain
        audio_stereo[i, 1] = audio_mono[i] * right_gain
    
    # Normalize audio to prevent clipping
    max_val = np.max(np.abs(audio_stereo))
    if max_val > 0:
        audio_stereo = audio_stereo * 0.8 / max_val
    
    # Convert to 16-bit PCM
    audio_data_int16 = (audio_stereo * 32767).astype(np.int16)
    
    return audio_data_int16, freq_profile, time_array


def audio_array_to_base64(audio_data, sample_rate=44100):
    """Convert audio numpy array to base64 encoded WAV string."""
    buffer = io.BytesIO()
    wavfile.write(buffer, sample_rate, audio_data)
    buffer.seek(0)
    audio_base64 = base64.b64encode(buffer.read()).decode()
    return f"data:audio/wav;base64,{audio_base64}"


# =============================================================================
# DOWNSAMPLING FUNCTIONS (DECIMATION FOR ALIASING)
# =============================================================================

def downsample_audio_decimation(audio_data, original_sample_rate, target_sample_rate):
    """
    Downsample audio using simple decimation (no anti-aliasing filter).
    This creates realistic aliasing artifacts for educational purposes.
    
    Parameters:
    - audio_data: numpy array of audio samples
    - original_sample_rate: original sample rate in Hz
    - target_sample_rate: target sample rate in Hz (absolute value)
    
    Returns:
    - downsampled_audio: decimated audio array
    - new_sample_rate: new sample rate after decimation
    """
    if target_sample_rate >= original_sample_rate:
        return audio_data, original_sample_rate
    
    # Calculate decimation factor (must be integer)
    decimation_factor = int(original_sample_rate / target_sample_rate)
    if decimation_factor < 1:
        decimation_factor = 1
    
    # Handle stereo vs mono - simple decimation (take every Nth sample)
    if len(audio_data.shape) > 1:
        # Stereo: decimate both channels
        downsampled_audio = audio_data[::decimation_factor, :]
    else:
        # Mono: decimate single channel
        downsampled_audio = audio_data[::decimation_factor]
    
    # Calculate new sample rate
    new_sample_rate = original_sample_rate // decimation_factor
    
    # Ensure output is int16 (same as input should be)
    if downsampled_audio.dtype != np.int16:
        # If it's float, convert properly
        if downsampled_audio.dtype in [np.float32, np.float64]:
            downsampled_audio = (downsampled_audio * 32767).astype(np.int16)
        else:
            downsampled_audio = downsampled_audio.astype(np.int16)
    
    return downsampled_audio, new_sample_rate


# =============================================================================
# FREQUENCY EXTRACTION FUNCTIONS
# =============================================================================

def extract_smooth_doppler_frequencies(
    audio_data, 
    sample_rate, 
    nperseg=512, 
    freq_range=(300, 1800)
):
    """Extract dominant frequencies from audio using spectrogram analysis."""
    # Convert to mono if stereo
    if len(audio_data.shape) > 1:
        audio_data = np.mean(audio_data, axis=1)
    
    # Normalize audio
    audio_data = audio_data / np.max(np.abs(audio_data))
    
    # Compute spectrogram
    frequencies, times, Sxx = signal.spectrogram(
        audio_data,
        fs=sample_rate,
        nperseg=nperseg,
        noverlap=nperseg * 7 // 8,
        window='hann',
        scaling='density'
    )
    
    # Filter frequency range
    freq_mask = (frequencies >= freq_range[0]) & (frequencies <= freq_range[1])
    filtered_frequencies = frequencies[freq_mask]
    filtered_Sxx = Sxx[freq_mask, :]
    
    # Extract dominant frequency for each time frame
    dominant_frequencies = []
    frame_amplitudes = []
    
    for i in range(filtered_Sxx.shape[1]):
        frame_power = filtered_Sxx[:, i]
        frame_amplitudes.append(np.sum(frame_power))
        
        if np.sum(frame_power) > 0:
            peak_idx = np.argmax(frame_power)
            
            # Parabolic interpolation for sub-bin accuracy
            if 0 < peak_idx < len(frame_power) - 1:
                alpha = frame_power[peak_idx - 1]
                beta = frame_power[peak_idx]
                gamma = frame_power[peak_idx + 1]
                p = 0.5 * (alpha - gamma) / (alpha - 2 * beta + gamma)
                freq_resolution = filtered_frequencies[1] - filtered_frequencies[0]
                precise_freq = filtered_frequencies[peak_idx] + p * freq_resolution
            else:
                precise_freq = filtered_frequencies[peak_idx]
            
            dominant_frequencies.append(precise_freq)
        else:
            dominant_frequencies.append(0)
    
    dominant_frequencies = np.array(dominant_frequencies)
    frame_amplitudes = np.array(frame_amplitudes)
    
    # Smooth frequencies with Savitzky-Golay filter
    if len(dominant_frequencies) > 10:
        window_length = min(11, len(dominant_frequencies) // 2 * 2 + 1)
        dominant_frequencies = signal.savgol_filter(
            dominant_frequencies, 
            window_length=window_length, 
            polyorder=2
        )
    
    # Find frequency at maximum amplitude
    max_amp_idx = np.argmax(frame_amplitudes)
    freq_at_max_amp = dominant_frequencies[max_amp_idx]
    time_at_max_amp = times[max_amp_idx]
    
    return (
        dominant_frequencies, 
        times, 
        frame_amplitudes, 
        freq_at_max_amp, 
        time_at_max_amp
    )


def wav_contents_to_freq_array(contents, nperseg=512):
    """Convert uploaded WAV file contents to frequency analysis data."""
    content_type, content_string = contents.split(',')
    decoded = base64.b64decode(content_string)
    sample_rate, audio_data = wavfile.read(io.BytesIO(decoded))
    
    freqs, times, amplitudes, freq_at_max_amp, time_at_max_amp = \
        extract_smooth_doppler_frequencies(audio_data, sample_rate, nperseg)
    
    return (
        audio_data, 
        sample_rate, 
        freqs, 
        times, 
        amplitudes, 
        freq_at_max_amp, 
        time_at_max_amp
    )


# =============================================================================
# DOPPLER SIMULATOR FUNCTIONS
# =============================================================================

def compute_observed_freq(source_f, speed_ms, car_x, observer_x, lateral):
    """Calculate observed frequency using Doppler effect equations."""
    dx = observer_x - car_x
    r = math.hypot(dx, lateral)
    
    # Calculate radial velocity component
    v_radial = 0 if r == 0 else speed_ms * (dx / r)
    
    # Doppler formula
    denom = SOUND_SPEED - v_radial
    if abs(denom) < 1e-9:
        denom = math.copysign(1e-9, denom)
    
    f_obs = source_f * (SOUND_SPEED / denom)
    
    return f_obs, v_radial, r

def compute_source_frequency(filename, freq_at_max_amp):
    """Compute source frequency and predicted velocity from filename and observed frequency."""
    if hf is None:
        return "H5 file not available", "N/A"
    
    basename = secure_filename(filename)
    match = re.match(r"([A-Za-z0-9]+)_(\d+)", basename)
    
    if not match:
        return "Invalid filename format", "N/A"
    
    vehicle_name, gt_speed_str = match.groups()
    gt_speed = int(gt_speed_str)
    
    if vehicle_name not in VEHICLE_NAME_MAP:
        return "Vehicle is not present", "N/A"
    
    vehicle_h5_key = VEHICLE_NAME_MAP[vehicle_name]
    
    try:
        speed_est = np.array(hf[vehicle_h5_key + '_speeds_est_all'], dtype=np.float64)
        speed_gt = np.array(hf[vehicle_h5_key + '_speeds_gt'], dtype=int)
    except:
        return "Data not found in H5 file", "N/A"
    
    if gt_speed not in speed_gt:
        return "GT speed not found in H5", "N/A"
    
    # Get predicted speed
    gt_index = np.where(speed_gt == gt_speed)[0][0]
    predicted_speed_kmh = speed_est[19][gt_index]
    predicted_speed_ms = predicted_speed_kmh / 3.6
    
    # Doppler formula
    source_freq = freq_at_max_amp * (SOUND_SPEED - predicted_speed_ms) / SOUND_SPEED
    
    return (
        f"{source_freq:.2f} Hz",
        f"{predicted_speed_kmh:.2f} km/h"
    )

def get_initial_animation_state():
    """Return initial animation state."""
    style = {
        'position': 'absolute',
        'left': '10%',
        'top': '50%',
        'fontSize': '50px',
        'transform': 'translateY(-50%)',
        'filter': 'drop-shadow(2px 2px 4px rgba(0,0,0,0.3))',
        'transition': 'left 0.04s linear'
    }
    return (
        True,
        'stopped',
        '0',
        f"{START_X:.1f} m",
        "0.00 s",
        "--- Hz",
        "Click START",
        style
    )


def handle_start_stop(anim_state, speed_val, speed_unit, speed_ms, 
                      lateral, source_f):
    """Handle start/stop button press."""
    style = {
        'position': 'absolute',
        'left': '10%',
        'top': '50%',
        'fontSize': '50px',
        'transform': 'translateY(-50%)',
        'filter': 'drop-shadow(2px 2px 4px rgba(0,0,0,0.3))',
        'transition': 'left 0.04s linear'
    }
    
    if anim_state == 'stopped':
        ts = time.time()
        car_x0 = START_X
        f0, _, _ = compute_observed_freq(source_f, speed_ms, car_x0, OBSERVER_X, lateral)
        
        info = ""
        
        return (
            False,
            'running',
            str(ts),
            f"{car_x0:.1f} m",
            "0.00 s",
            f"{f0:.2f} Hz",
            info,
            style
        )
    else:
        return (
            True,
            'stopped',
            '0',
            f"{START_X:.1f} m",
            "0.00 s",
            "--- Hz",
            "",
            style
        )


def handle_animation_step(start_ts, n_intervals, speed_ms, source_f, lateral):
    """Handle animation step during running state."""
    try:
        ts = float(start_ts)
        t = time.time() - ts
    except:
        t = n_intervals / DISPLAY_HZ
    
    car_x = START_X + speed_ms * t
    
    if speed_ms > 0 and car_x >= END_X:
        style = {
            'position': 'absolute',
            'left': '90%',
            'top': '50%',
            'fontSize': '50px',
            'transform': 'translateY(-50%)',
            'filter': 'drop-shadow(2px 2px 4px rgba(0,0,0,0.3))',
            'transition': 'left 0.04s linear'
        }
        trip_duration = (END_X - START_X) / max(speed_ms, 1e-9)
        return (
            True,
            'stopped',
            '0',
            f"{END_X:.1f} m",
            f"{trip_duration:.2f} s",
            "--- Hz",
            "",
            style
        )
    
    f_obs, v_radial, r = compute_observed_freq(
        source_f, speed_ms, car_x, OBSERVER_X, lateral
    )
    
    frac = (car_x - START_X) / TOTAL_DISTANCE
    left_pct = 10 + frac * 80
    
    style = {
        'position': 'absolute',
        'left': f'{left_pct}%',
        'top': '50%',
        'fontSize': '50px',
        'transform': 'translateY(-50%)',
        'filter': 'drop-shadow(2px 2px 4px rgba(0,0,0,0.3))',
        'transition': 'left 0.04s linear'
    }
    
    info = ""
    
    return (
        False,
        'running',
        start_ts,
        f"{car_x:.1f} m",
        f"{t:.2f} s",
        f"{f_obs:.3f} Hz",
        info,
        style
    )

# =============================================================================
# CALLBACKS
# =============================================================================
def doppler_callbacks(app):
    # Client-side callback for Play button
    app.clientside_callback(
        """
        function(n_clicks) {
            if (n_clicks) {
                var audio = document.getElementById('html5-audio-player');
                if (audio) {
                    audio.play();
                    return false;
                }
            }
            return true;
        }
        """,
        Output('audio-update-interval', 'disabled'),
        Input('audio-play-btn', 'n_clicks'),
        prevent_initial_call=True
    )
    
    # Client-side callback for Stop button
    app.clientside_callback(
        """
        function(n_clicks) {
            if (n_clicks) {
                var audio = document.getElementById('html5-audio-player');
                if (audio) {
                    audio.pause();
                    audio.currentTime = 0;
                }
            }
            return true;
        }
        """,
        Output('audio-update-interval', 'disabled', allow_duplicate=True),
        Input('audio-stop-btn', 'n_clicks'),
        prevent_initial_call=True
    )
    
    # Client-side callback for Volume control
    app.clientside_callback(
        """
        function(volume) {
            var audio = document.getElementById('html5-audio-player');
            if (audio) {
                audio.volume = volume / 100.0;
            }
            return window.dash_clientside.no_update;
        }
        """,
        Output('audio-volume-slider', 'id'),
        Input('audio-volume-slider', 'value')
    )
    
    # Client-side callback for updating progress bar
    app.clientside_callback(
        """
        function(n_intervals) {
            var audio = document.getElementById('html5-audio-player');
            if (!audio) {
                return [{'width': '0%', 'height': '100%', 'background': 'linear-gradient(90deg, #667eea 0%, #764ba2 100%)', 'borderRadius': '4px', 'transition': 'width 0.1s linear'}, '0:00', '0:00'];
            }
            
            var currentTime = audio.currentTime;
            var duration = audio.duration;
            
            if (isNaN(duration) || duration === 0) {
                return [{'width': '0%', 'height': '100%', 'background': 'linear-gradient(90deg, #667eea 0%, #764ba2 100%)', 'borderRadius': '4px', 'transition': 'width 0.1s linear'}, '0:00', '0:00'];
            }
            
            var progress = (currentTime / duration) * 100;
            
            function formatTime(seconds) {
                var mins = Math.floor(seconds / 60);
                var secs = Math.floor(seconds % 60);
                return mins + ':' + (secs < 10 ? '0' : '') + secs;
            }
            
            var currentTimeStr = formatTime(currentTime);
            var durationStr = formatTime(duration);
            var progressStyle = {
                'width': progress.toFixed(2) + '%',
                'height': '100%',
                'background': 'linear-gradient(90deg, #667eea 0%, #764ba2 100%)',
                'borderRadius': '4px',
                'transition': 'width 0.1s linear'
            };
            
            return [progressStyle, currentTimeStr, durationStr];
        }
        """,
        [
            Output('audio-progress-bar', 'style'),
            Output('audio-current-time', 'children'),
            Output('audio-total-time', 'children')
        ],
        Input('audio-update-interval', 'n_intervals'),
        prevent_initial_call=False
    )
    
    # Client-side callback to force audio reload when src changes
    app.clientside_callback(
        """
        function(src) {
            var audio = document.getElementById('html5-audio-player');
            if (audio && src) {
                audio.load();
                console.log('Audio reloaded with new source');
            }
            return window.dash_clientside.no_update;
        }
        """,
        Output('html5-audio-player', 'id'),
        Input('html5-audio-player', 'src')
    )
    
    @app.callback(
        Output('doppler-content', 'children'),
        Input('url', 'pathname'),
    )
    def display_page(pathname):
        """Route to appropriate page based on URL."""
        if pathname == "/doppler-viewer/detection":
            return create_detection_layout()
        elif pathname == "/doppler-viewer/generation":
            return create_generation_layout()
        else:
            return html.Div()


    @app.callback(
        [
            Output('audio-player-section', 'children'),
            Output('original-audio-store', 'children'),
            Output('sample-rate-store', 'children')
        ],
        Input('upload-wav', 'contents'),
        State('upload-wav', 'filename')
    )
    def create_audio_player(contents, filename):
        """Create custom audio player with downsampling controls when file is uploaded."""
        if contents is None:
            return html.Div(), "", ""
        
        try:
            import json
            
            # Parse the uploaded audio
            content_type, content_string = contents.split(',')
            decoded = base64.b64decode(content_string)
            sample_rate, audio_data = wavfile.read(io.BytesIO(decoded))
            
            # Store original audio as base64 JSON
            audio_store = {
                'data': audio_data.tolist(),
                'sample_rate': int(sample_rate)
            }
            
            audio_json = json.dumps(audio_store)
            
            # Generate sample rate options for slider (ABSOLUTE VALUES)
            max_rate = int(sample_rate)
            min_rate = 2000  # Minimum 2kHz
            
            # Calculate a reasonable step size (e.g., 100 Hz increments)
            step_size = 100
            
            # Create compact audio player with downsampling controls
            player_layout = dbc.Card([
                dbc.CardBody([
                    html.H5("🎧 Audio Player", style={
                        'marginBottom': '10px',
                        'color': '#667eea',
                        'fontSize': '15px',
                        'fontWeight': '700'
                    }),
                    
                    # File name display
                    html.Div([
                        html.Span("📄 ", style={'fontSize': '14px'}),
                        html.Span(filename, style={
                            'fontWeight': '600',
                            'color': '#333',
                            'fontSize': '11px'
                        })
                    ], style={
                        'marginBottom': '10px',
                        'padding': '6px',
                        'background': '#f8f9fa',
                        'borderRadius': '5px',
                        'border': '1px solid #e9ecef'
                    }),
                    
                    # DOWNSAMPLING CONTROLS
                    html.Div([
                        html.H6("🔬 Aliasing Control", style={
                            'marginBottom': '8px',
                            'color': '#e74c3c',
                            'fontWeight': 'bold',
                            'fontSize': '13px'
                        }),
                        
                        # Slider for sample rate (ABSOLUTE VALUES)
                        html.Div([
                            dcc.Slider(
                                id='downsample-slider',
                                min=min_rate,
                                max=max_rate,
                                step=step_size,
                                value=max_rate,
                                marks={},
                                tooltip={"placement": "bottom", "always_visible": True}
                            )
                        ], style={'marginBottom': '8px'}),
                        
                        # Downsample button
                        dbc.Button(
                            "⚡ APPLY",
                            id='downsample-btn',
                            color="danger",
                            size="sm",
                            style={
                                'width': '100%',
                                'fontWeight': '700',
                                'fontSize': '12px',
                                'borderRadius': '5px',
                                'marginBottom': '8px'
                            }
                        )
                    ], style={
                        'padding': '10px',
                        'background': '#fff5f5',
                        'borderRadius': '6px',
                        'border': '2px solid #e74c3c',
                        'marginBottom': '10px'
                    }),
                    
                    # Custom Audio Player (compact)
                    html.Div([
                        # Progress bar
                        html.Div([
                            html.Div(id='audio-progress-bar', style={
                                'width': '0%',
                                'height': '100%',
                                'background': 'linear-gradient(90deg, #667eea 0%, #764ba2 100%)',
                                'borderRadius': '3px',
                                'transition': 'width 0.1s linear'
                            })
                        ], style={
                            'width': '100%',
                            'height': '5px',
                            'background': '#e9ecef',
                            'borderRadius': '3px',
                            'marginBottom': '8px',
                            'overflow': 'hidden'
                        }),
                        
                        # Time display
                        html.Div([
                            html.Span(id='audio-current-time', children='0:00', style={'fontSize': '10px', 'color': '#666', 'fontWeight': '600'}),
                            html.Span(' / ', style={'color': '#999', 'margin': '0 2px', 'fontSize': '10px'}),
                            html.Span(id='audio-total-time', children='0:00', style={'fontSize': '10px', 'color': '#666', 'fontWeight': '600'})
                        ], style={'textAlign': 'center', 'marginBottom': '8px'}),
                        
                        # Control buttons
                        html.Div([
                            dbc.ButtonGroup([
                                dbc.Button("▶", id='audio-play-btn', color="success", size="sm", style={'fontWeight': '600', 'fontSize': '11px'}),
                                dbc.Button("■", id='audio-stop-btn', color="danger", size="sm", style={'fontWeight': '600', 'fontSize': '11px'})
                            ], style={'width': '100%'})
                        ], style={'marginBottom': '8px'}),
                        
                        # Volume control (compact)
                        html.Div([
                            html.Label("🔊", style={'fontWeight': '600', 'marginBottom': '4px', 'display': 'block', 'color': '#333', 'fontSize': '10px'}),
                            dcc.Slider(
                                id='audio-volume-slider',
                                min=0,
                                max=100,
                                value=80,
                                marks={0: '0', 100: '100'},
                                tooltip={"placement": "bottom", "always_visible": False}
                            )
                        ]),
                        
                        # Hidden HTML5 audio element
                        html.Audio(id='html5-audio-player', src=contents, style={'display': 'none'}),
                        
                        # Interval for updating progress
                        dcc.Interval(id='audio-update-interval', interval=100, disabled=True)
                    ])
                ], style={'padding': '12px'})
            ], style={
                'boxShadow': '0 2px 4px rgba(0, 0, 0, 0.08)',
                'borderRadius': '8px',
                'marginBottom': '12px',
                'background': 'linear-gradient(145deg, #ffffff 0%, #f8f9fa 100%)',
                'border': '1px solid #e9ecef'
            })
            
            return player_layout, audio_json, str(sample_rate)
            
        except Exception as e:
            return html.Div([
                html.P(f"Error loading audio: {str(e)}", style={'color': 'red', 'fontSize': '11px'})
            ]), "", ""


    @app.callback(
        [
            Output('html5-audio-player', 'src'),
            Output('waveform-graph', 'figure', allow_duplicate=True)
        ],
        Input('downsample-btn', 'n_clicks'),
        [
            State('downsample-slider', 'value'),
            State('original-audio-store', 'children'),
            State('sample-rate-store', 'children'),
            State('upload-wav', 'filename'),
            State('upload-wav', 'contents')
        ],
        prevent_initial_call=True
    )
    def apply_downsampling(n_clicks, target_sample_rate, audio_json, sample_rate_str, filename, original_contents):
        """Apply decimation downsampling and update audio player + waveform."""
        if n_clicks is None or n_clicks == 0:
            return dash.no_update, dash.no_update
        
        try:
            import json
            
            # Load original audio from store
            audio_store = json.loads(audio_json)
            original_audio = np.array(audio_store['data'])
            original_sample_rate = audio_store['sample_rate']
            
            # FIX: Check if slider is at maximum - return ORIGINAL signal (both audio playback AND waveform)
            if target_sample_rate >= original_sample_rate - 100:
                # Return the ORIGINAL uploaded audio file directly (no processing at all)
                # This restores BOTH the audio playback and waveform to their original state
                audio_src = original_contents
                
                # Display original waveform in BLUE
                audio_time = np.arange(len(original_audio)) / float(original_sample_rate)
                if len(original_audio.shape) > 1:
                    plot_audio = original_audio[:, 0]
                else:
                    plot_audio = original_audio
                
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=audio_time,
                    y=plot_audio,
                    mode='lines',
                    line=dict(color='#667eea', width=1),
                    name='Original Signal'
                ))
                fig.update_layout(
                    title=f"Waveform Analysis - Original Signal",
                    xaxis_title="Time [s]",
                    yaxis_title="Amplitude",
                    height=700,
                    showlegend=True,
                    margin=dict(l=50, r=30, t=40, b=40),
                    template="plotly_white",
                    xaxis=dict(
                        rangeslider=dict(visible=False),
                        autorange=True,
                        constrain='domain'
                    ),
                    yaxis=dict(
                        autorange=True,
                        constrain='domain'
                    ),
                    autosize=True
                )
                
                # Return original audio source (playback) and original waveform (visual)
                return audio_src, fig
            else:
                # Apply DOWNSAMPLING when slider is below maximum
                final_audio, final_sample_rate = downsample_audio_decimation(
                    original_audio, 
                    original_sample_rate, 
                    target_sample_rate
                )
                
                # Convert to int16 if not already
                if final_audio.dtype != np.int16:
                    final_audio = final_audio.astype(np.int16)
                
                # Convert downsampled audio to base64 WAV
                audio_base64 = audio_array_to_base64(final_audio, final_sample_rate)
                
                # Display downsampled waveform in RED
                audio_time = np.arange(len(final_audio)) / float(final_sample_rate)
                if len(final_audio.shape) > 1:
                    plot_audio = final_audio[:, 0]
                else:
                    plot_audio = final_audio
                
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=audio_time,
                    y=plot_audio,
                    mode='lines',
                    line=dict(color='red', width=1),
                    name='Downsampled Signal'
                ))
                fig.update_layout(
                    title=f"Waveform Analysis - Downsampled at {final_sample_rate} Hz",
                    xaxis_title="Time [s]",
                    yaxis_title="Amplitude",
                    height=700,
                    showlegend=True,
                    margin=dict(l=50, r=30, t=40, b=40),
                    template="plotly_white",
                    xaxis=dict(
                        rangeslider=dict(visible=False),
                        autorange=True,
                        constrain='domain'
                    ),
                    yaxis=dict(
                        autorange=True,
                        constrain='domain'
                    ),
                    autosize=True
                )
                
                # Return downsampled audio source (playback) and downsampled waveform (visual)
                return audio_base64, fig
            
        except Exception as e:
            return dash.no_update, dash.no_update


    @app.callback(
        Output('audio-player-container', 'children'),
        Input('generate-audio-button', 'n_clicks'),
        [
            State('source-freq', 'value'),
            State('speed-input', 'value'),
            State('speed-unit', 'value'),
            State('lateral-input', 'value')
        ],
        prevent_initial_call=True
    )
    def generate_audio(n_clicks, source_freq, speed_input, speed_unit, lateral_offset):
        """Generate Doppler effect audio."""
        if n_clicks is None or n_clicks == 0:
            return html.Div()
        
        try:
            # Parse inputs
            source_f = float(source_freq) if source_freq else 800.0
            lateral = float(lateral_offset) if lateral_offset else 30.0
            speed_val = float(speed_input) if speed_input else 60.0
            speed_ms = speed_val / 3.6 if speed_unit == 'kmh' else speed_val
            
            # Generate audio
            audio_data, freq_profile, time_array = generate_doppler_audio(
                source_f, speed_ms, lateral
            )
            
            # Convert to base64 for audio player
            audio_base64 = audio_array_to_base64(audio_data)
            
            # Create audio player
            audio_player = html.Div([
                html.H4("Generated Doppler Audio (Stereo)", style={'color': 'green'}),
                html.P("🎧 Use headphones for best spatial effect!", style={'fontStyle': 'italic', 'color': '#666'}),
                html.Audio(
                    src=audio_base64,
                    controls=True,
                    style={'width': '80%'}
                )
            ])
            
            return audio_player
            
        except Exception as e:
            error_msg = html.Div([
                html.H4("Error Generating Audio", style={'color': 'red'}),
                html.P(f"Error: {str(e)}")
            ])
            return error_msg


    @app.callback(
        [
            Output('waveform-graph', 'figure'),
            Output('metrics-display', 'children'),
            Output('file-info', 'children'),
            Output('max-freq', 'children'),
            Output('source-freq-display', 'children')
        ],
        Input('upload-wav', 'contents'),
        State('upload-wav', 'filename')
    )
    def update_detection_output(contents, filename):
        """Process uploaded WAV file and display analysis results."""
        if contents is None:
            return (
                go.Figure().update_layout(
                    title="Upload a WAV file to see waveform",
                    xaxis_title="Time [s]",
                    yaxis_title="Amplitude",
                    height=600,
                    template="plotly_white"
                ), 
                html.Div(), "", "", ""
            )
        
        try:
            # Extract frequency data from WAV
            audio_data, sample_rate, freqs, times, amplitudes, \
                freq_at_max_amp, time_at_max_amp = wav_contents_to_freq_array(contents)
            
            # Prepare waveform data
            audio_time = np.arange(len(audio_data)) / float(sample_rate)
            if len(audio_data.shape) > 1:
                audio_data = audio_data[:, 0]
            
            # Create waveform plot
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=audio_time,
                y=audio_data,
                mode='lines',
                line=dict(color='#667eea', width=1),
                name='Signal'
            ))
            fig.update_layout(
                title=f"Waveform Analysis",
                xaxis_title="Time [s]",
                yaxis_title="Amplitude",
                height=700,
                template="plotly_white",
                margin=dict(l=50, r=30, t=40, b=40),
                xaxis=dict(
                    rangeslider=dict(visible=False),
                    autorange=True
                ),
                yaxis=dict(
                    autorange=True
                )
            )
            
            # Compute source frequency and predicted velocity
            estimated_freq_text, estimated_velocity_text = compute_source_frequency(
                filename,
                freq_at_max_amp
            )
            
            # Create metrics display
            metrics_display = dbc.Row([
                dbc.Col([
                    html.Div([
                        html.Div("Predicted Velocity", style={
                            'fontSize': '11px',
                            'color': '#888',
                            'textTransform': 'uppercase',
                            'marginBottom': '4px',
                            'fontWeight': '600'
                        }),
                        html.Div(estimated_velocity_text, style={
                            'fontSize': '20px',
                            'fontWeight': 'bold',
                            'color': '#e74c3c'
                        })
                    ], style={
                        'padding': '12px',
                        'background': '#fff5f5',
                        'borderRadius': '6px',
                        'textAlign': 'center',
                        'border': '2px solid #e74c3c'
                    })
                ], md=6),
                
                dbc.Col([
                    html.Div([
                        html.Div("Source Frequency", style={
                            'fontSize': '11px',
                            'color': '#888',
                            'textTransform': 'uppercase',
                            'marginBottom': '4px',
                            'fontWeight': '600'
                        }),
                        html.Div(estimated_freq_text, style={
                            'fontSize': '20px',
                            'fontWeight': 'bold',
                            'color': '#27ae60'
                        })
                    ], style={
                        'padding': '12px',
                        'background': '#f0fff4',
                        'borderRadius': '6px',
                        'textAlign': 'center',
                        'border': '2px solid #27ae60'
                    })
                ], md=6)
            ], style={'marginBottom': '10px'})
            
            return fig, metrics_display, "", estimated_velocity_text, estimated_freq_text
        
        except Exception as e:
            error_fig = go.Figure().update_layout(
                title=f"Error: {str(e)}",
                xaxis_title="Time [s]",
                yaxis_title="Amplitude",
                height=600,
                template="plotly_white"
            )
            return error_fig, html.Div(), "", f"Error: {str(e)}", ""

    @app.callback(
        [
            Output('interval', 'disabled'),
            Output('animation-state', 'children'),
            Output('start-ts', 'children'),
            Output('car-pos-display', 'children'),
            Output('time-display', 'children'),
            Output('freq-display', 'children'),
            Output('info', 'children'),
            Output('car-emoji', 'style')
        ],
        [
            Input('start-button', 'n_clicks'),
            Input('interval', 'n_intervals')
        ],
        [
            State('animation-state', 'children'),
            State('speed-input', 'value'),
            State('speed-unit', 'value'),
            State('source-freq', 'value'),
            State('lateral-input', 'value'),
            State('start-ts', 'children')
        ]
    )
    def update_animation(
        n_clicks,
        n_intervals,
        anim_state,
        speed_input,
        speed_unit,
        source_freq,
        lateral_offset,
        start_ts
    ):
        """Update animation state and car position."""
        ctx = dash.callback_context
        
        # Initial state
        if not ctx.triggered:
            return get_initial_animation_state()
        
        # Parse trigger
        trig = ctx.triggered[0]['prop_id'].split('.')[0]
        
        # Parse inputs with defaults
        try:
            source_f = float(source_freq)
            lateral = float(lateral_offset)
            speed_val = float(speed_input)
        except:
            source_f, lateral, speed_val = 800.0, 30.0, 60.0
        
        speed_ms = speed_val / 3.6 if speed_unit == 'kmh' else speed_val
        
        # Handle start/stop button
        if trig == 'start-button':
            return handle_start_stop(anim_state, speed_val, speed_unit, speed_ms, 
                                    lateral, source_f)
        
        # Handle animation step
        if trig == 'interval' and anim_state == 'running':
            return handle_animation_step(start_ts, n_intervals, speed_ms, 
                                        source_f, lateral)
        
        return dash.no_update
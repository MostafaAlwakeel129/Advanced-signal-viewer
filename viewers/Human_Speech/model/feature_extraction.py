import librosa
import numpy as np
import pyworld as pw


def extract_audio_features(audio, sr, num_features=28):
    """
    Extracts audio features exactly as in training:
    - 28 MFCC features
    - 28 Chroma features
    - 6 Spectral Contrast features (adjusted for low sample rates)
    Total: 62 features (before correlation filtering)

    Returns the mean of each feature across time.
    """
    try:
        # Calculate maximum number of bands based on Nyquist frequency
        # Nyquist frequency = sr / 2
        # Each band needs some frequency space, so we limit n_bands
        nyquist_freq = sr / 2

        # Spectral contrast needs at least 200 Hz per band
        # So max_bands = nyquist_freq / 200
        max_bands_for_sr = max(1, int(nyquist_freq / 200))

        # Use the minimum of: requested bands (6), num_features, and what SR allows
        n_bands_contrast = min(6, num_features, max_bands_for_sr)

        print(f"Extracting features: SR={sr}Hz, n_bands_contrast={n_bands_contrast}")

        # Extract MFCC features (28)
        mfcc_features = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=num_features)

        # Extract Chroma features (28)
        chroma_features = librosa.feature.chroma_stft(y=audio, sr=sr, n_chroma=num_features)

        # Extract Spectral Contrast features (up to 6, adjusted for SR)
        contrast_features = librosa.feature.spectral_contrast(
            y=audio,
            sr=sr,
            n_bands=n_bands_contrast,
            fmin=50.0  # Lower fmin for low sample rates
        )

        # If we got fewer bands than expected (6), pad with zeros
        if contrast_features.shape[0] < 6:
            padding = np.zeros((6 - contrast_features.shape[0], contrast_features.shape[1]))
            contrast_features = np.vstack([contrast_features, padding])

        # Concatenate all features
        all_features = np.concatenate((mfcc_features, chroma_features, contrast_features), axis=0)

        # Take the mean along the time axis (axis=1)
        audio_features_mean = np.mean(all_features, axis=1)

        return audio_features_mean

    except Exception as e:
        print(f"Error in feature extraction: {e}")
        import traceback
        traceback.print_exc()
        # Return None to indicate failure
        return None


def get_pitch_contour(audio_data, sr):
    """
    Extracts pitch contour using pyworld.
    Used for visualization purposes.
    """
    try:
        # Skip pitch extraction for very low sample rates
        if sr < 1000:
            print(f"Sample rate too low for pitch extraction: {sr}Hz")
            return np.array([]), np.array([])

        audio_data = audio_data.astype('double')
        _f0, t = pw.dio(audio_data, sr)
        f0 = pw.stonemask(audio_data, _f0, t, sr)
        return t, f0
    except Exception as e:
        print(f"Error extracting pitch contour: {e}")
        return np.array([]), np.array([])
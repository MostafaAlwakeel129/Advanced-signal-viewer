import tensorflow as tf
import pickle
import numpy as np
import pandas as pd
import os
from .feature_extraction import extract_audio_features
from .anti_aliasing_model_loader import apply_antialiasing

# Define paths
ASSETS_DIR = os.path.join(os.path.dirname(__file__), 'assets')
MODEL_PATH = os.path.join(ASSETS_DIR, 'gender_model.h5')
SCALER_PATH = os.path.join(ASSETS_DIR, 'scaler.pkl')
ENCODER_PATH = os.path.join(ASSETS_DIR, 'label_encoder.pkl')
SELECTED_FEATURES_PATH = os.path.join(ASSETS_DIR, 'selected_features.pkl')

# Load artifacts
try:
    model = tf.keras.models.load_model(MODEL_PATH)
    print(f"✓ Model loaded from {MODEL_PATH}")

    with open(SCALER_PATH, 'rb') as f:
        scaler = pickle.load(f)
    print(f"✓ Scaler loaded from {SCALER_PATH}")

    with open(ENCODER_PATH, 'rb') as f:
        le = pickle.load(f)
    print(f"✓ Label encoder loaded from {ENCODER_PATH}")

    # Load selected feature indices (after correlation filtering)
    if os.path.exists(SELECTED_FEATURES_PATH):
        with open(SELECTED_FEATURES_PATH, 'rb') as f:
            selected_feature_indices = pickle.load(f)
        print(f"✓ Selected features loaded: {len(selected_feature_indices)} features")
    else:
        # If no feature selection file exists, use all 62 features
        selected_feature_indices = None
        print("⚠ No selected_features.pkl found. Using all 62 features.")

except IOError as e:
    print(f"❌ Error loading model artifacts: {e}")
    print("Please ensure you have the following files in model/assets/:")
    print("  - gender_model.h5")
    print("  - scaler.pkl")
    print("  - label_encoder.pkl")
    print("  - selected_features.pkl (optional)")
    model, scaler, le, selected_feature_indices = None, None, None, None


def predict_gender(audio_data, sr):
    """
    Predicts gender from audio data using the loaded model and scaler.
    Follows the exact preprocessing pipeline from training:
    1. Extract 62 features (28 MFCC + 28 Chroma + 6 Contrast)
    2. Filter to selected features (if feature selection was applied)
    3. Scale using MinMaxScaler
    4. Predict using the model
    """
    if not all([model, scaler, le]):
        return "Model not loaded", 0.0

    try:
        # Step 1: Extract all 62 features
        features_62 = extract_audio_features(audio_data, sr, num_features=28)

        if features_62 is None:
            return "Feature extraction failed", 0.0

        # Step 2: Apply feature selection if available
        if selected_feature_indices is not None:
            features_selected = features_62[selected_feature_indices]
        else:
            features_selected = features_62

        # Step 3: Reshape for scaling (needs to be 2D)
        features_reshaped = features_selected.reshape(1, -1)

        # Step 4: Scale using the fitted scaler
        features_scaled = scaler.transform(features_reshaped)

        # Step 5: Predict
        prediction = model.predict(features_scaled, verbose=0)
        probability = prediction[0][0]

        # Step 6: Convert probability to class (0 or 1)
        predicted_class_index = (probability > 0.5).astype(int)

        # Step 7: Decode label (Female=0, Male=1 typically)
        predicted_class_label = le.inverse_transform([predicted_class_index])[0]

        # Return label and the confidence for the predicted class
        confidence = probability if predicted_class_index == 1 else (1 - probability)

        return predicted_class_label, confidence

    except Exception as e:
        print(f"❌ Error during prediction: {e}")
        import traceback
        traceback.print_exc()
        return "Error", 0.0


def predict_anti_alias(audio_data, sr):
    """
    Apply CNN-based anti-aliasing to restore audio quality.
    
    This function uses a trained U-Net style CNN model to remove aliasing
    artifacts and restore high-frequency content in degraded audio.
    
    Args:
        audio_data: numpy array of audio samples (aliased/degraded)
        sr: sample rate of the input audio
        
    Returns:
        restored_audio: numpy array of restored audio at 16kHz
        restored_sr: sample rate of restored audio (16000 Hz)
        
    The model:
    1. Resamples input to 16kHz (preserves aliasing artifacts)
    2. Converts to mel spectrogram (128 mel bins)
    3. Runs through trained CNN to restore quality
    4. Converts back to audio waveform
    5. Returns restored audio at 16kHz
    """
    try:
        print(f"🔧 Applying CNN anti-aliasing model...")
        print(f"   Input: {len(audio_data)} samples at {sr}Hz")
        
        # Apply the CNN-based anti-aliasing
        restored_audio, restored_sr = apply_antialiasing(audio_data, sr)
        
        print(f"   Output: {len(restored_audio)} samples at {restored_sr}Hz")
        print(f"   ✅ Anti-aliasing completed successfully")
        
        return restored_audio, restored_sr
        
    except Exception as e:
        print(f"❌ Error during anti-aliasing: {e}")
        import traceback
        traceback.print_exc()
        
        # Fallback: return original audio if anti-aliasing fails
        print("⚠️  Falling back to original audio (no restoration applied)")
        return audio_data, sr
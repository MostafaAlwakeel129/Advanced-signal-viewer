import numpy as np
from tensorflow.keras.models import load_model
from viewers.ecg.config import MODEL_PATH, MODEL_INPUT_SIZE, DIAGNOSIS_LABELS

class ECGPredictor:
    """Handles ECG diagnosis prediction using trained model"""

    def __init__(self, model_path=MODEL_PATH):
        """Load the trained model"""
        self.model = load_model(model_path)
        self.labels = DIAGNOSIS_LABELS

    def predict(self, metadata, signal_scaled):
        """
        Predict diagnosis from SCALED ECG signal

        Args:
            metadata (np.ndarray): Patient metadata
            signal_scaled (np.ndarray): PRE-SCALED ECG signal from data_loader.prepare_for_model()

        Returns:
            dict: Prediction results
        """
        try:
            # Signal is already scaled by data_loader, just prepare inputs
            X_test = np.expand_dims(metadata, axis=0)
            Y_test = np.expand_dims(signal_scaled, axis=0)

            # Get predictions
            predictions = self.model.predict([X_test, Y_test], verbose=0)
            pred_index = np.argmax(predictions, axis=1)[0]
            pred_label = self.labels[pred_index]
            confidence = np.max(predictions)

            return {
                'label': pred_label,
                'confidence': confidence,
                'success': True,
                'error': None
            }

        except Exception as e:
            return {
                'label': None,
                'confidence': None,
                'success': False,
                'error': str(e)
            }

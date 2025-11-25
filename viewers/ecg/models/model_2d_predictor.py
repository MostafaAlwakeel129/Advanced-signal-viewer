# =================================================================
# SOLUTION: Add Model Architecture to model_2d_predictor.py
# =================================================================

# FILE: models/model_2d_predictor.py
# REPLACE THE ENTIRE FILE WITH THIS VERSION

"""
2D XOR Image-based ECG Predictor with CNN Architecture
"""
import numpy as np
import io
from PIL import Image
import plotly.graph_objs as go
import torch
import torch.nn as nn
from torchvision import transforms


# =================================================================
# COPY THE CNN ARCHITECTURE FROM YOUR TRAINING CODE
# =================================================================

class CNNClassifier(nn.Module):
    """Custom CNN for XOR image classification - MUST MATCH TRAINING CODE"""

    def __init__(self, num_classes=5):  # Default 5 classes
        super(CNNClassifier, self).__init__()

        # Convolutional layers
        self.features = nn.Sequential(
            # Block 1
            nn.Conv2d(3, 32, kernel_size=3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.Conv2d(32, 32, kernel_size=3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
            nn.Dropout2d(0.25),

            # Block 2
            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.Conv2d(64, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
            nn.Dropout2d(0.25),

            # Block 3
            nn.Conv2d(64, 128, kernel_size=3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),
            nn.Conv2d(128, 128, kernel_size=3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
            nn.Dropout2d(0.25),

            # Block 4
            nn.Conv2d(128, 256, kernel_size=3, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            nn.Conv2d(256, 256, kernel_size=3, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
            nn.Dropout2d(0.25),
        )

        # Calculate flattened size
        # Input: 600x800 -> After 4 poolings: 37x50
        self.flatten_size = 256 * 37 * 50

        # Fully connected layers
        self.classifier = nn.Sequential(
            nn.Linear(self.flatten_size, 512),
            nn.BatchNorm1d(512),
            nn.ReLU(inplace=True),
            nn.Dropout(0.5),
            nn.Linear(512, 256),
            nn.BatchNorm1d(256),
            nn.ReLU(inplace=True),
            nn.Dropout(0.5),
            nn.Linear(256, num_classes)
        )

    def forward(self, x):
        x = self.features(x)
        x = torch.flatten(x, 1)
        x = self.classifier(x)
        return x


# =================================================================
# ECG2DPredictor CLASS
# =================================================================

class ECG2DPredictor:
    """Handles 2D image-based ECG diagnosis using XOR representation"""

    def __init__(self, model_path, framework='pytorch', num_classes=5):
        """
        Load the trained 2D model

        Args:
            model_path (str): Path to trained model (.pth file)
            framework (str): 'pytorch' or 'tensorflow'
            num_classes (int): Number of output classes
        """
        self.framework = framework
        self.model_path = model_path
        self.num_classes = num_classes
        self.model = None
        self.labels = None
        self.loaded = False
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

        # Try to load model
        success = self._load_model()

        if not success:
            print(f"⚠️  2D Model initialization failed - predictor disabled")
            print(f"   To enable: Place model file at {model_path}")

    def _load_model(self):
        """Load PyTorch model with architecture"""
        import os

        # Check if model file exists
        if not os.path.exists(self.model_path):
            print(f"❌ 2D Model file not found: {self.model_path}")
            print(f"   Expected location: {self.model_path}")
            print(f"   Train model first or copy from training directory")
            self.loaded = False
            return False

        try:
            print(f"📦 Loading 2D model from: {self.model_path}")

            # Load checkpoint
            checkpoint = torch.load(self.model_path, map_location=self.device)

            # Create model architecture
            self.model = CNNClassifier(num_classes=self.num_classes)

            # Load weights
            if 'model_state_dict' in checkpoint:
                # Load from training checkpoint format
                self.model.load_state_dict(checkpoint['model_state_dict'])
                print(f"✅ Loaded model weights from checkpoint")

                # Print additional info if available
                if 'val_acc' in checkpoint:
                    print(f"   Model validation accuracy: {checkpoint['val_acc']:.4f}")
            else:
                # Load from state_dict directly
                self.model.load_state_dict(checkpoint)
                print(f"✅ Loaded model weights directly")

            # Move to device and set to eval mode
            self.model.to(self.device)
            self.model.eval()

            # Define transforms
            self.transform = transforms.Compose([
                transforms.Resize((600, 800)),  # Must match training size
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406],
                                     std=[0.229, 0.224, 0.225])
            ])

            print(f"✅ PyTorch 2D model loaded successfully")
            print(f"   Device: {self.device}")
            print(f"   Input size: 600x800")
            print(f"   Number of classes: {self.num_classes}")

            self.loaded = True
            self._load_labels()
            return True

        except Exception as e:
            print(f"❌ Error loading 2D model: {e}")
            import traceback
            traceback.print_exc()
            self.loaded = False
            return False

    def _load_labels(self):
        """Load label mapping - use diagnosis labels from config"""
        import os
        import json

        # Use diagnosis labels from config
        from viewers.ecg.config import DIAGNOSIS_LABELS
        self.labels = DIAGNOSIS_LABELS.copy()  # ['NORM', 'MI', 'STTC', 'CD', 'HYP']

        # print(f"✅ Using diagnosis labels: {self.labels}")

    def is_loaded(self):
        """Check if model is loaded and ready"""
        return self.loaded

    def generate_xor_image(self, signal, fs, channel, chunk_period, duration, threshold):
        """
        Generate XOR image from signal

        Args:
            signal (np.ndarray): ECG signal
            fs (int): Sampling frequency
            channel (int): Channel index
            chunk_period (float): Chunk period in seconds
            duration (float): Duration in seconds
            threshold (float): XOR threshold

        Returns:
            PIL.Image: Generated XOR image
        """
        from viewers.ecg.utils.visualization import create_xor_chunks_plot

        try:
            # Create XOR plot (record_index=0 for temp visualization)
            fig = create_xor_chunks_plot(signal, fs, channel, chunk_period,
                                         duration, threshold, record_index=0)

            # Convert figure to image
            img_bytes = fig.to_image(format="png", width=800, height=600)
            image = Image.open(io.BytesIO(img_bytes)).convert('RGB')

            return image

        except Exception as e:
            print(f"❌ Error generating XOR image: {e}")
            raise

    def predict(self, signal, fs, channel=1, chunk_period=5.0, duration=10.0, threshold=0.05):
        """
        Predict diagnosis from ECG signal using 2D XOR representation

        Args:
            signal (np.ndarray): ECG signal
            fs (int): Sampling frequency
            channel (int): Channel to use (default: 1)
            chunk_period (float): Chunk period for XOR (default: 5.0s)
            duration (float): Duration for XOR (default: 10.0s)
            threshold (float): XOR threshold (default: 0.05)

        Returns:
            dict: Prediction results
        """
        if not self.loaded:
            return {
                'success': False,
                'label': None,
                'confidence': None,
                'error': 'Model not loaded. Check model file path and dependencies.'
            }

        try:
            # Generate XOR image
            print(f"🖼️  Generating XOR image (channel={channel}, period={chunk_period}s, duration={duration}s)")
            image = self.generate_xor_image(signal, fs, channel, chunk_period, duration, threshold)

            # Predict
            prediction, confidence = self._predict_pytorch(image)

            # Get label
            label = self.labels[prediction] if self.labels and prediction < len(self.labels) else f"Class {prediction}"

            print(f"✅ Prediction: {label} (confidence: {confidence:.2%})")

            return {
                'success': True,
                'label': label,
                'confidence': confidence,
                'predicted_class': prediction,
                'error': None
            }

        except Exception as e:
            import traceback
            print(f"❌ Prediction error:")
            traceback.print_exc()
            return {
                'success': False,
                'label': None,
                'confidence': None,
                'error': str(e)
            }

    def _predict_pytorch(self, image):
        """Predict using PyTorch model"""
        try:
            # Preprocess image
            image_tensor = self.transform(image).unsqueeze(0).to(self.device)

            # Predict
            with torch.no_grad():
                output = self.model(image_tensor)
                probabilities = torch.softmax(output, dim=1)
                confidence, prediction = torch.max(probabilities, 1)

            return prediction.item(), confidence.item()

        except Exception as e:
            print(f"❌ PyTorch prediction error: {e}")
            raise


# =================================================================
# CHANGES TO callbacks/graph.py
# =================================================================

# At the top of register_graph_callbacks function, REPLACE:

def register_graph_callbacks(app, data_loader, predictor):
    """Register all graph callbacks"""

    # Initialize 2D predictor with architecture
    model_2d_predictor = None

    try:
        from viewers.ecg.models.model_2d_predictor import ECG2DPredictor

        # IMPORTANT: Specify correct path and number of classes
        model_2d_predictor = ECG2DPredictor(
            model_path='viewers/ecg/data&model/xor_classifier_pytorch_best.pth',  # Use _best.pth
            framework='pytorch',
            num_classes=5  # Adjust if your model has different number of classes
        )

        if not model_2d_predictor.is_loaded():
            print("⚠️  2D model predictor created but model not loaded")
            model_2d_predictor = None
        else:
            print("✅ 2D model predictor ready for inference")

    except ImportError as e:
        print(f"⚠️  Cannot import 2D model predictor: {e}")
        print(f"   Install dependencies: pip install torch torchvision")
        model_2d_predictor = None

    except Exception as e:
        print(f"⚠️  2D model initialization failed: {e}")
        import traceback
        traceback.print_exc()
        model_2d_predictor = None

    # ... rest of callbacks ...


# =================================================================
# COPY MODEL FILE TO CORRECT LOCATION
# =================================================================

"""
After training, you need to copy the model file:

FROM: models/xor_classifier_pytorch_best.pth (training directory)
TO:   viewers/ecg/data&model/xor_classifier_pytorch_best.pth (app directory)

Terminal command:
cp models/xor_classifier_pytorch_best.pth viewers/ecg/data&model/

Also copy the label mapping:
cp xor_dataset/label_mapping.json viewers/ecg/data&model/
"""

# =================================================================
# ALTERNATIVE: If using ResNet instead of CNN
# =================================================================

# If you trained with ResNet50, add this to model_2d_predictor.py:

from torchvision import models


def build_resnet_model(num_classes, pretrained=False):
    """Build ResNet50 model - must match training architecture"""
    model = models.resnet50(pretrained=pretrained)

    # Replace final layer (must match training)
    num_ftrs = model.fc.in_features
    model.fc = nn.Sequential(
        nn.Linear(num_ftrs, 512),
        nn.ReLU(inplace=True),
        nn.Dropout(0.5),
        nn.Linear(512, 256),
        nn.ReLU(inplace=True),
        nn.Dropout(0.5),
        nn.Linear(256, num_classes)
    )

    return model


# Then in _load_model(), choose architecture based on model_type:

def __init__(self, model_path, framework='pytorch', num_classes=5, model_type='cnn'):
    # ... existing code ...
    self.model_type = model_type  # 'cnn' or 'resnet'


def _load_model(self):
    # ... existing code ...

    # Create model architecture based on type
    if self.model_type == 'cnn':
        self.model = CNNClassifier(num_classes=self.num_classes)
    elif self.model_type == 'resnet':
        self.model = build_resnet_model(num_classes=self.num_classes)
    else:
        raise ValueError(f"Unknown model type: {self.model_type}")

    # ... rest of loading code ...
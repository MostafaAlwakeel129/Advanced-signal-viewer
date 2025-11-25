"""
Anti-Aliasing Model Loader
Place this file in: viewers/Human_Speech/model/anti_aliasing_model_loader.py
"""

import torch
import torch.nn as nn
import numpy as np
import librosa
import os

# ============================================================================
# MODEL ARCHITECTURE (copied from notebook)
# ============================================================================

class ResidualBlock(nn.Module):
    def __init__(self, channels):
        super().__init__()
        self.conv1 = nn.Conv2d(channels, channels, 3, padding=1)
        self.bn1 = nn.BatchNorm2d(channels)
        self.conv2 = nn.Conv2d(channels, channels, 3, padding=1)
        self.bn2 = nn.BatchNorm2d(channels)
        self.relu = nn.ReLU(inplace=True)
    
    def forward(self, x):
        residual = x
        out = self.relu(self.bn1(self.conv1(x)))
        out = self.bn2(self.conv2(out))
        out += residual
        out = self.relu(out)
        return out


class EfficientAntiAliasingNet(nn.Module):
    def __init__(self, base_channels=48):
        super().__init__()
        
        c = base_channels
        
        # Encoder
        self.enc1 = nn.Sequential(
            nn.Conv2d(1, c, 3, padding=1),
            nn.BatchNorm2d(c),
            nn.ReLU(inplace=True),
            ResidualBlock(c)
        )
        self.enc2 = nn.Sequential(
            nn.Conv2d(c, c*2, 3, stride=2, padding=1),
            nn.BatchNorm2d(c*2),
            nn.ReLU(inplace=True),
            ResidualBlock(c*2)
        )
        self.enc3 = nn.Sequential(
            nn.Conv2d(c*2, c*4, 3, stride=2, padding=1),
            nn.BatchNorm2d(c*4),
            nn.ReLU(inplace=True),
            ResidualBlock(c*4)
        )
        
        # Bottleneck
        self.bottleneck = nn.Sequential(
            nn.Conv2d(c*4, c*8, 3, stride=2, padding=1),
            nn.BatchNorm2d(c*8),
            nn.ReLU(inplace=True),
            ResidualBlock(c*8),
            ResidualBlock(c*8)
        )
        
        # Decoder
        self.dec3 = nn.Sequential(
            nn.ConvTranspose2d(c*8, c*4, 4, stride=2, padding=1),
            nn.BatchNorm2d(c*4),
            nn.ReLU(inplace=True),
            ResidualBlock(c*4)
        )
        self.dec2 = nn.Sequential(
            nn.ConvTranspose2d(c*8, c*2, 4, stride=2, padding=1),
            nn.BatchNorm2d(c*2),
            nn.ReLU(inplace=True),
            ResidualBlock(c*2)
        )
        self.dec1 = nn.Sequential(
            nn.ConvTranspose2d(c*4, c, 4, stride=2, padding=1),
            nn.BatchNorm2d(c),
            nn.ReLU(inplace=True),
            ResidualBlock(c)
        )
        
        # Output
        self.out = nn.Sequential(
            nn.Conv2d(c*2, c, 3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(c, 1, 1),
            nn.Sigmoid()
        )
    
    def forward(self, x):
        # Encoder with skip connections
        e1 = self.enc1(x)
        e2 = self.enc2(e1)
        e3 = self.enc3(e2)
        
        # Bottleneck
        b = self.bottleneck(e3)
        
        # Decoder with skip connections
        d3 = self.dec3(b)
        if d3.shape[2:] != e3.shape[2:]:
            d3 = nn.functional.interpolate(d3, size=e3.shape[2:], mode='bilinear', align_corners=True)
        d3 = torch.cat([d3, e3], dim=1)
        
        d2 = self.dec2(d3)
        if d2.shape[2:] != e2.shape[2:]:
            d2 = nn.functional.interpolate(d2, size=e2.shape[2:], mode='bilinear', align_corners=True)
        d2 = torch.cat([d2, e2], dim=1)
        
        d1 = self.dec1(d2)
        if d1.shape[2:] != e1.shape[2:]:
            d1 = nn.functional.interpolate(d1, size=e1.shape[2:], mode='bilinear', align_corners=True)
        d1 = torch.cat([d1, e1], dim=1)
        
        return self.out(d1)


# ============================================================================
# CONFIGURATION (from notebook)
# ============================================================================

class AAConfig:
    """Anti-aliasing model configuration"""
    sr = 16000           # Target sample rate
    duration = 1.5       # Audio duration in seconds
    n_fft = 1024
    hop_length = 256
    n_mels = 128
    base_channels = 48


# ============================================================================
# GLOBAL MODEL INSTANCE
# ============================================================================

_aa_model = None
_aa_config = AAConfig()
_device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')


def load_antialiasing_model(model_path=None):
    """
    Load the anti-aliasing model from .pth file
    
    Args:
        model_path: Path to best_model.pth file
                   If None, looks in viewers/Human_Speech/model/assets/
    """
    global _aa_model
    
    if _aa_model is not None:
        return _aa_model
    
    # Default path
    if model_path is None:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        model_path = os.path.join(current_dir, 'assets', 'best_model.pth')
    
    print(f"Loading anti-aliasing model from: {model_path}")
    
    try:
        # Try loading with weights_only=False but handle missing Config class
        # Load checkpoint (weights_only=False for PyTorch 2.6+ compatibility with numpy objects)
        checkpoint = torch.load(model_path, map_location=_device, weights_only=False)
        
        # Create model
        _aa_model = EfficientAntiAliasingNet(base_channels=_aa_config.base_channels)
        
        # Load state dict
        _aa_model.load_state_dict(checkpoint['model_state_dict'])
        _aa_model = _aa_model.to(_device)
        _aa_model.eval()
        
        print(f"✅ Anti-aliasing model loaded successfully on {_device}")
        try:
            print(f"   Epoch: {checkpoint['epoch']}")
            print(f"   Val Loss: {checkpoint['val_loss']:.6f}")
        except:
            print(f"   (Checkpoint metadata not available)")
        
        return _aa_model
        
    except AttributeError as e:
        # If Config class is missing, try loading with pickle workaround
        print(f"⚠️  Handling Config class error, loading model weights only...")
        
        # Create a dummy Config class to handle the pickle error
        class Config:
            pass
        
        # Make Config available in __main__ namespace for unpickling
        import sys
        import __main__
        __main__.Config = Config
        
        # Now try loading again
        checkpoint = torch.load(model_path, map_location=_device, weights_only=False)
        
        # Create model
        _aa_model = EfficientAntiAliasingNet(base_channels=_aa_config.base_channels)
        
        # Load state dict
        _aa_model.load_state_dict(checkpoint['model_state_dict'])
        _aa_model = _aa_model.to(_device)
        _aa_model.eval()
        
        print(f"✅ Anti-aliasing model loaded successfully on {_device}")
        try:
            print(f"   Epoch: {checkpoint['epoch']}")
            print(f"   Val Loss: {checkpoint['val_loss']:.6f}")
        except:
            print(f"   (Checkpoint metadata not available)")
        
        return _aa_model


def apply_antialiasing(audio_data, sample_rate):
    """
    Apply anti-aliasing to restore audio quality
    Processes long audio in chunks to preserve full length
    
    Args:
        audio_data: numpy array of audio samples (aliased/degraded)
        sample_rate: sample rate of the audio
        
    Returns:
        restored_audio: numpy array of restored audio at 16kHz
        restored_sr: sample rate (16000)
    """
    global _aa_model, _aa_config, _device
    
    # Load model if not loaded
    if _aa_model is None:
        load_antialiasing_model()
    
    # Step 1: Resample to target SR (16kHz) if needed
    if sample_rate != _aa_config.sr:
        audio_resampled = librosa.resample(
            audio_data, 
            orig_sr=sample_rate, 
            target_sr=_aa_config.sr
        )
    else:
        audio_resampled = audio_data.copy()
    
    # Step 2: Process in chunks if audio is longer than model duration
    chunk_length = int(_aa_config.sr * _aa_config.duration)  # 24000 samples (1.5s)
    total_length = len(audio_resampled)
    
    if total_length <= chunk_length:
        # Audio is short enough, process as single chunk
        restored_chunks = [_process_chunk(audio_resampled, chunk_length)]
    else:
        # Split into overlapping chunks for smooth transitions
        hop_length_chunks = chunk_length // 2  # 50% overlap
        restored_chunks = []
        
        for start in range(0, total_length, hop_length_chunks):
            end = min(start + chunk_length, total_length)
            chunk = audio_resampled[start:end]
            
            # Pad last chunk if needed
            if len(chunk) < chunk_length:
                chunk = np.pad(chunk, (0, chunk_length - len(chunk)))
            
            restored_chunk = _process_chunk(chunk, chunk_length)
            restored_chunks.append((start, restored_chunk))
            
            # Stop if we've covered the audio
            if end >= total_length:
                break
        
        # Combine chunks with crossfading
        audio_restored = _combine_chunks(restored_chunks, total_length, hop_length_chunks)
        return audio_restored, _aa_config.sr
    
    # For single chunk, just return it trimmed to original length
    audio_restored = restored_chunks[0][:total_length]
    return audio_restored, _aa_config.sr


def _process_chunk(audio_chunk, target_length):
    """Process a single chunk through the CNN model"""
    global _aa_model, _aa_config, _device
    
    # Normalize
    audio_normalized = audio_chunk / (np.max(np.abs(audio_chunk)) + 1e-8)
    
    # Convert to mel spectrogram
    mel_spec = librosa.feature.melspectrogram(
        y=audio_normalized,
        sr=_aa_config.sr,
        n_fft=_aa_config.n_fft,
        hop_length=_aa_config.hop_length,
        n_mels=_aa_config.n_mels
    )
    
    # Convert to log scale and normalize
    mel_spec_db = librosa.power_to_db(mel_spec, ref=np.max)
    mel_spec_normalized = (mel_spec_db + 80) / 80
    
    # Run through model
    with torch.no_grad():
        input_tensor = torch.FloatTensor(mel_spec_normalized).unsqueeze(0).unsqueeze(0).to(_device)
        output_mel = _aa_model(input_tensor).squeeze().cpu().numpy()
    
    # Convert back to audio
    output_mel_db = output_mel * 80 - 80
    output_mel_power = librosa.db_to_power(output_mel_db)
    audio_restored = librosa.feature.inverse.mel_to_audio(
        output_mel_power,
        sr=_aa_config.sr,
        n_fft=_aa_config.n_fft,
        hop_length=_aa_config.hop_length
    )
    
    # Ensure correct length
    if len(audio_restored) < target_length:
        audio_restored = np.pad(audio_restored, (0, target_length - len(audio_restored)))
    else:
        audio_restored = audio_restored[:target_length]
    
    return audio_restored


def _combine_chunks(chunk_list, total_length, hop_length):
    """Combine overlapping chunks with crossfading"""
    output = np.zeros(total_length)
    weights = np.zeros(total_length)
    
    for start, chunk in chunk_list:
        end = min(start + len(chunk), total_length)
        chunk_trimmed = chunk[:end - start]
        
        # Create fade weights (triangular window)
        fade_len = min(hop_length, len(chunk_trimmed))
        fade_in = np.linspace(0, 1, fade_len)
        fade_out = np.linspace(1, 0, fade_len)
        
        chunk_weights = np.ones(len(chunk_trimmed))
        chunk_weights[:fade_len] *= fade_in
        chunk_weights[-fade_len:] *= fade_out
        
        # Add weighted chunk
        output[start:end] += chunk_trimmed * chunk_weights
        weights[start:end] += chunk_weights
    
    # Normalize by weights
    weights = np.maximum(weights, 1e-8)  # Avoid division by zero
    output = output / weights
    
    return output


# ============================================================================
# TESTING
# ============================================================================

if __name__ == "__main__":
    print("Testing anti-aliasing model loader...")
    
    # Test loading
    try:
        model = load_antialiasing_model()
        print("✅ Model loaded successfully")
        
        # Test inference with dummy data
        dummy_audio = np.random.randn(8000)  # 0.5 seconds at 16kHz
        restored, sr = apply_antialiasing(dummy_audio, 16000)
        print(f"✅ Inference successful: {len(restored)} samples at {sr}Hz")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
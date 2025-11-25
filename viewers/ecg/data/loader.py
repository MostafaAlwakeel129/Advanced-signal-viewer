from io import BytesIO
import numpy as np
from scipy import signal as scipy_signal
from viewers.ecg.config import DATA_PATH_500HZ, SCALER_PATH, MODEL_INPUT_SIZE
import zipfile
import os
import pickle
import joblib


class ECGDataLoader:
    """
    Handles loading and accessing ECG data

    ARCHITECTURE:
    - Loads 500Hz unscaled data as single source
    - Downsamples on-demand for visualization
    - Scales on-demand for model (using saved scaler)
    - Simple, clean, single source of truth
    """

    def __init__(self, data_path=DATA_PATH_500HZ, scaler_path=SCALER_PATH):
        """
        Initialize data loader

        Args:
            data_path (str): Path to 500Hz NPZ file (unscaled data)
            scaler_path (str): Path to saved scaler (.pkl or .joblib)
        """
        self.data_path = data_path
        self.scaler_path = scaler_path
        self.original_data_path = data_path
        self.original_scaler_path = scaler_path

        # Data storage
        self.data_500hz = None  # 500Hz unscaled source
        self.X = None  # Metadata
        self.Z = None  # Labels
        self.scaler = None  # Scaler for model input

        # Constants
        self.source_sampling_rate = 500

        # Load data and scaler
        self.load_data(data_path)
        self.load_scaler(scaler_path)

    def load_scaler(self, scaler_path):
        """
        Load the saved scaler from model training

        Args:
            scaler_path (str): Path to scaler file (.pkl or .joblib)

        Returns:
            bool: Success status
        """
        if not os.path.exists(scaler_path):
            print(f"⚠️  Scaler not found at {scaler_path}")
            print(f"   Model predictions may be inaccurate without scaling")
            self.scaler = None
            return False

        try:
            # Try joblib first (sklearn standard)
            if scaler_path.endswith('.joblib'):
                self.scaler = joblib.load(scaler_path)
            # Try pickle
            elif scaler_path.endswith('.pkl'):
                with open(scaler_path, 'rb') as f:
                    self.scaler = pickle.load(f)
            else:
                # Try both
                try:
                    self.scaler = joblib.load(scaler_path)
                except:
                    with open(scaler_path, 'rb') as f:
                        self.scaler = pickle.load(f)

            print(f"✅ Scaler loaded from {scaler_path}")

            # Print scaler info
            scaler_type = type(self.scaler).__name__
            print(f"   Type: {scaler_type}")

            # Check if it has scale_ and mean_ attributes (StandardScaler)
            if hasattr(self.scaler, 'mean_') and hasattr(self.scaler, 'scale_'):
                print(f"   Features: {len(self.scaler.mean_)}")

            return True

        except Exception as e:
            print(f"❌ Error loading scaler: {e}")
            print(f"   Will use unscaled data (predictions may be poor)")
            self.scaler = None
            return False

    def load_data(self, data_path):
        """
        Load 500Hz unscaled data from specified path

        Args:
            data_path (str): Path to NPZ file

        Returns:
            bool: Success status
        """
        try:
            data = np.load(data_path)

            # NEW: Only need Y_test (unscaled), not Y_test_non_scaled
            # Support both old format (Y_test + Y_test_non_scaled) and new (Y_test only)
            if 'Y_test_non_scaled' in data:
                signal_key = 'Y_test_non_scaled'
            # elif 'Y_test' in data:
            #     # Old format compatibility
            #     signal_key = 'Y_test_non_scaled'
            #     print(f"⚠️  Using old format (Y_test_non_scaled)")
            else:
                print(f"❌ No signal data found (need Y_test)")
                return False

            # Validate required keys
            if not all(key in data for key in ['X_test', signal_key, 'Z_test']):
                print(f"❌ Missing required keys in {data_path}")
                return False

            # Store data
            self.data_500hz = data
            self.X = data['X_test']
            self.Y = data[signal_key]  # Unscaled signals
            self.Z = data['Z_test']

            # Get signal info
            num_records = self.X.shape[0]
            num_samples = self.Y.shape[1]
            num_channels = self.Y.shape[2]

            # Auto-detect sampling rate
            estimated_duration = 10  # seconds
            estimated_fs = num_samples / estimated_duration

            if estimated_fs < 200:
                print(f"⚠️  Data appears to be {estimated_fs:.0f}Hz, not 500Hz")
                self.source_sampling_rate = int(estimated_fs)
            else:
                self.source_sampling_rate = 500

            print(f"✅ Loaded ECG data: {num_records} records")
            print(f"   Source rate: {self.source_sampling_rate}Hz (unscaled)")
            print(f"   Samples: {num_samples}, Channels: {num_channels}")

            return True

        except Exception as e:
            print(f"❌ Error loading data: {e}")
            return False

    def reload_original(self):
        """Reload the original preloaded data and scaler"""
        success_data = self.load_data(self.original_data_path)
        success_scaler = self.load_scaler(self.original_scaler_path)

        if success_data:
            print(f"✅ Preloaded data restored")
        return success_data

    def scale_signal(self, signal):
        """
        Scale signal using the loaded scaler

        Args:
            signal (np.ndarray): Unscaled signal (samples, channels)

        Returns:
            np.ndarray: Scaled signal
        """
        if self.scaler is None:
            print(f"⚠️  No scaler available, returning unscaled signal")
            return signal

        try:
            # Reshape for scaler: (samples, channels) -> (samples * channels,)
            original_shape = signal.shape
            signal_flat = signal.reshape(-1, signal.shape[-1])

            # Scale
            signal_scaled = self.scaler.transform(signal_flat)

            # Reshape back
            signal_scaled = signal_scaled.reshape(original_shape)

            return signal_scaled

        except Exception as e:
            print(f"⚠️  Error scaling signal: {e}, returning unscaled")
            return signal

    def downsample_signal(self, signal, original_fs, target_fs):
        """
        Downsample signal from original_fs to target_fs

        Args:
            signal (np.ndarray): Input signal (samples, channels)
            original_fs (int): Original sampling frequency
            target_fs (int): Target sampling frequency

        Returns:
            np.ndarray: Downsampled signal
        """
        if target_fs >= original_fs:
            return signal

        # Calculate new number of samples
        ratio = target_fs / original_fs
        num_samples_new = int(signal.shape[0] * ratio)

        # Resample each channel
        downsampled_channels = []
        for ch in range(signal.shape[1]):
            downsampled = scipy_signal.resample(signal[:, ch], num_samples_new)
            downsampled_channels.append(downsampled)

        return np.column_stack(downsampled_channels)

    def get_record(self, record_index, target_sampling_rate=None):
        """
        Get a specific ECG record at specified sampling rate
        Returns UNSCALED data for visualization

        Args:
            record_index (int): Index of the record
            target_sampling_rate (int): Target sampling rate (25-500 Hz)

        Returns:
            tuple: (metadata, signal_unscaled, signal_scaled, target, actual_fs)
                   Note: signal_scaled is None (scale on-demand for model)
        """
        if self.data_500hz is None:
            raise ValueError("No data loaded")

        if record_index >= len(self.X):
            raise IndexError(f"Record index {record_index} out of range")

        # Get metadata and target
        metadata = self.X[record_index]
        target = self.Z[record_index]

        # Default to 100Hz if not specified
        if target_sampling_rate is None:
            target_sampling_rate = 100

        # Get 500Hz unscaled source
        signal_500hz = self.Y[record_index]

        # Downsample if needed
        if target_sampling_rate == self.source_sampling_rate:
            signal = signal_500hz
            actual_fs = self.source_sampling_rate
        else:
            signal = self.downsample_signal(signal_500hz, self.source_sampling_rate, target_sampling_rate)
            actual_fs = target_sampling_rate

        # Return unscaled signal (for visualization)
        # Scaled version is None - scale on-demand when needed
        return metadata, signal, None, target, actual_fs

    def prepare_for_model(self, signal, current_fs):
        """
        Prepare signal for model:
        1. Resample to 100Hz
        2. Pad/truncate to MODEL_INPUT_SIZE
        3. Apply scaling using saved scaler

        Args:
            signal (np.ndarray): Unscaled signal at any sampling rate
            current_fs (int): Current sampling frequency

        Returns:
            np.ndarray: Scaled signal ready for model (MODEL_INPUT_SIZE x channels)
        """
        # Step 1: Resample to 100Hz
        if current_fs != 100:
            signal_100hz = self.downsample_signal(signal, current_fs, 100)
        else:
            signal_100hz = signal

        # Step 2: Pad or truncate to MODEL_INPUT_SIZE
        if signal_100hz.shape[0] > MODEL_INPUT_SIZE:
            signal_100hz = signal_100hz[:MODEL_INPUT_SIZE, :]
        elif signal_100hz.shape[0] < MODEL_INPUT_SIZE:
            pad_length = MODEL_INPUT_SIZE - signal_100hz.shape[0]
            signal_100hz = np.pad(signal_100hz, ((0, pad_length), (0, 0)), mode='edge')

        # Step 3: Apply scaling
        signal_scaled = self.scale_signal(signal_100hz)

        return signal_scaled

    def load_from_zip(self, zip_file_path):
        """Load data from uploaded zip file"""
        try:
            with zipfile.ZipFile(zip_file_path, 'r') as archive:
                npz_files = [f for f in archive.namelist() if f.endswith('.npz')]
                if not npz_files:
                    return False, "No .npz file found in zip"

                # Look for 500Hz file
                target_file = None
                for f in npz_files:
                    if '500' in f.lower():
                        target_file = f
                        break

                if not target_file:
                    target_file = npz_files[0]

                # Load NPZ
                file_data = archive.read(target_file)
                success, message = self.load_from_npz(BytesIO(file_data))

                if not success:
                    return False, message

                # Look for scaler in zip (optional)
                scaler_files = [f for f in archive.namelist()
                                if f.endswith(('.pkl', '.joblib')) and 'scaler' in f.lower()]

                if scaler_files:
                    scaler_data = archive.read(scaler_files[0])
                    try:
                        self.scaler = pickle.loads(scaler_data)
                        print(f"✅ Scaler loaded from zip: {scaler_files[0]}")
                    except:
                        try:
                            self.scaler = joblib.loads(scaler_data)
                            print(f"✅ Scaler loaded from zip: {scaler_files[0]}")
                        except:
                            print(f"⚠️  Could not load scaler from zip")

                return True, f"Loaded {target_file}"

        except Exception as e:
            return False, f"Error loading zip: {str(e)}"

    def load_from_npz(self, npz_file_path):
        """Load data from uploaded .npz file"""
        try:
            data = np.load(npz_file_path)

            # Check for Y_test (new format) or Y_test_non_scaled (old format)
            if 'Y_test' in data:
                signal_key = 'Y_test'
            elif 'Y_test_non_scaled' in data:
                signal_key = 'Y_test_non_scaled'
            else:
                return False, "Invalid NPZ - no signal data found"

            # Validate other keys
            if not all(key in data for key in ['X_test', 'Z_test']):
                return False, "Invalid NPZ - missing X_test or Z_test"

            # Get signal info
            signal_shape = data[signal_key].shape
            num_samples = signal_shape[1]

            # Auto-detect sampling rate
            estimated_fs = num_samples / 10  # Assume 10-second records

            if estimated_fs < 200:
                return False, (
                    f"Data appears to be only {estimated_fs:.0f}Hz. "
                    f"This app requires 500Hz data. Please upload high-resolution data."
                )

            # Load data
            self.data_500hz = data
            self.X = data['X_test']
            self.Y = data[signal_key]
            self.Z = data['Z_test']
            self.source_sampling_rate = int(estimated_fs)

            print(f"✅ Uploaded {estimated_fs:.0f}Hz data (unscaled)")

            return True, f"Loaded {estimated_fs:.0f}Hz data"

        except Exception as e:
            return False, f"Error loading npz: {str(e)}"

    def get_num_records(self):
        """Get total number of records"""
        if self.data_500hz is None:
            return 0
        return self.X.shape[0]

    def get_num_leads(self):
        """Get number of leads"""
        if self.data_500hz is None:
            return 12
        return self.Y.shape[2]

    def get_data_info(self):
        """Get information about loaded data"""
        return {
            'has_data': self.data_500hz is not None,
            'has_scaler': self.scaler is not None,
            'num_records': self.get_num_records(),
            'source_sampling_rate': self.source_sampling_rate,
            'min_sampling_rate': 25,
            'max_sampling_rate': self.source_sampling_rate
        }
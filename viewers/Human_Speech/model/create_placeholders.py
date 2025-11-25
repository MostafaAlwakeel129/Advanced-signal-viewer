import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Dense, Dropout
import numpy as np
from sklearn.preprocessing import MinMaxScaler, LabelEncoder
import pickle
import os


def create_placeholder_files():
    """
    Creates dummy model, scaler, and encoder files based on your training pipeline.

    Feature extraction produces:
    - 28 MFCC features
    - 28 Chroma features
    - 6 Spectral Contrast features
    Total: 62 features (before correlation filtering)

    After correlation filtering (|corr| >= 0.1), you'll have fewer features.
    For this placeholder, we'll simulate having ~40 features after filtering.
    """
    ASSETS_DIR = os.path.join(os.path.dirname(__file__), 'assets')
    if not os.path.exists(ASSETS_DIR):
        os.makedirs(ASSETS_DIR)
        print(f"Created directory: {ASSETS_DIR}")

    # Simulate the number of features after correlation filtering
    # You should replace this with the actual number from your trained model
    N_FEATURES_AFTER_FILTERING = 40  # Adjust this based on your actual model

    print(f"\n{'=' * 60}")
    print(f"Creating placeholder files for gender recognition model")
    print(f"{'=' * 60}\n")

    # 1. Create and save LabelEncoder
    le = LabelEncoder()
    le.fit(['female', 'male'])  # Lowercase to match your training data
    with open(os.path.join(ASSETS_DIR, 'label_encoder.pkl'), 'wb') as f:
        pickle.dump(le, f)
    print("✓ Created label_encoder.pkl")
    print(f"  Classes: {le.classes_}")

    # 2. Create and save a dummy scaler (MinMaxScaler as in training)
    scaler = MinMaxScaler()
    # Fit on dummy data with the correct number of features after filtering
    dummy_data = np.random.rand(100, N_FEATURES_AFTER_FILTERING)
    scaler.fit(dummy_data)
    with open(os.path.join(ASSETS_DIR, 'scaler.pkl'), 'wb') as f:
        pickle.dump(scaler, f)
    print(f"✓ Created scaler.pkl")
    print(f"  Expecting {N_FEATURES_AFTER_FILTERING} features after filtering")

    # 3. Create selected feature indices (simulating correlation filtering)
    # This simulates keeping features with |correlation| >= 0.1
    # In reality, you should save the actual indices from your training
    all_feature_indices = np.arange(62)  # 62 total features before filtering
    # Randomly select N_FEATURES_AFTER_FILTERING indices (you should use actual ones)
    np.random.seed(42)
    selected_feature_indices = np.sort(np.random.choice(
        all_feature_indices,
        size=N_FEATURES_AFTER_FILTERING,
        replace=False
    ))

    with open(os.path.join(ASSETS_DIR, 'selected_features.pkl'), 'wb') as f:
        pickle.dump(selected_feature_indices, f)
    print(f"✓ Created selected_features.pkl")
    print(f"  Selected {len(selected_feature_indices)} features out of 62")

    # 4. Create and save a dummy model
    model = Sequential([
        Dense(128, activation='relu', input_shape=(N_FEATURES_AFTER_FILTERING,)),
        Dropout(0.3),
        Dense(64, activation='relu'),
        Dropout(0.2),
        Dense(32, activation='relu'),
        Dense(1, activation='sigmoid')  # Binary classification
    ])
    model.compile(
        optimizer='adam',
        loss='binary_crossentropy',
        metrics=['accuracy']
    )
    model.save(os.path.join(ASSETS_DIR, 'gender_model.h5'))
    print(f"✓ Created gender_model.h5")
    print(f"  Input shape: ({N_FEATURES_AFTER_FILTERING},)")
    print(f"  Output: Binary (0=female, 1=male)")

    print(f"\n{'=' * 60}")
    print(f"Placeholder files created in '{ASSETS_DIR}'")
    print(f"{'=' * 60}\n")
    print("⚠ IMPORTANT: Replace these placeholder files with your REAL trained files:")
    print("  1. gender_model.h5 - Your trained Keras model")
    print("  2. scaler.pkl - MinMaxScaler fitted on your training data")
    print("  3. label_encoder.pkl - LabelEncoder fitted on your training data")
    print("  4. selected_features.pkl - Indices of features after correlation filtering")
    print("\n📝 To export from your training notebook:")
    print("   import pickle")
    print("   # Save scaler")
    print("   with open('scaler.pkl', 'wb') as f:")
    print("       pickle.dump(scaler, f)")
    print("   # Save label encoder")
    print("   with open('label_encoder.pkl', 'wb') as f:")
    print("       pickle.dump(label_encoder, f)")
    print("   # Save selected feature indices")
    print("   selected_indices = dftrain_filtered.drop(columns=['gender']).columns")
    print("   # Convert column names to indices in the 62-feature array")
    print("   with open('selected_features.pkl', 'wb') as f:")
    print("       pickle.dump(selected_feature_indices, f)")
    print("   # Save model")
    print("   model.save('gender_model.h5')")


if __name__ == '__main__':
    create_placeholder_files()
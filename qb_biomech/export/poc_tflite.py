import tensorflow as tf
from qb_biomech.export.mobile_optimization import MobileOptimization
import os
import numpy as np

def run_conversion_poc():
    print("--- Phase 11: TFLite Conversion POC (No-Download Mode) ---")
    
    # 1. Create a dummy Biomechanics Metric Model (Simple MLP)
    # This simulates a model that predicts Throw Quality from 2D keypoints
    model = tf.keras.Sequential([
        tf.keras.layers.Dense(64, activation='relu', input_shape=(33 * 2,)), # 33 MediaPipe joints (x, y)
        tf.keras.layers.Dense(32, activation='relu'),
        tf.keras.layers.Dense(1, activation='sigmoid') # Quality Score
    ])
    
    model.compile(optimizer='adam', loss='binary_crossentropy')
    
    # Define paths
    export_dir = "models/export_test"
    tflite_path = "models/biomech_metric_v1_fp16.tflite"
    
    if not os.path.exists("models"):
        os.makedirs("models")
        
    # Save the model
    model.save(export_dir)
    print(f"Saved dummy Keras model to {export_dir}")
    
    # 2. Use our MobileOptimization engine to convert to FP16 TFLite
    optimizer = MobileOptimization()
    optimizer.convert_to_tflite(export_dir, tflite_path, quantization='float16')
    
    # 3. Verify the TFLite file
    if os.path.exists(tflite_path):
        print(f"✅ TFLite Export Successful: {os.path.getsize(tflite_path)} bytes")
        optimizer.verify_tflite_model(tflite_path)
    else:
        print("❌ TFLite Export Failed.")

if __name__ == "__main__":
    run_conversion_poc()

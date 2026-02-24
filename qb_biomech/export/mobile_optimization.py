import tensorflow as tf
import numpy as np
import os

class MobileOptimization:
    """
    Utilities for converting and optimizing biomechanics models for
    on-device mobile inference (TFLite).
    """

    @staticmethod
    def convert_to_tflite(keras_model_path, output_path, quantization='float16'):
        """
        Converts a Keras/SavedModel to TFLite format with specified quantization.
        """
        if not os.path.exists(keras_model_path):
            print(f"Error: Model path {keras_model_path} does not exist.")
            return

        converter = tf.lite.TFLiteConverter.from_saved_model(keras_model_path)
        
        # High-performance settings for mobile
        converter.optimizations = [tf.lite.Optimize.DEFAULT]
        
        if quantization == 'float16':
            converter.target_spec.supported_types = [tf.float16]
        elif quantization == 'int8':
            # INT8 requires a representative dataset for calibration
            # This is typically provided via a generator
            def representative_data_gen():
                for i in range(100):
                    # Yield random data matching model input shape
                    # In production, use a subset of real training data
                    data = np.random.rand(1, 224, 224, 3).astype(np.float32)
                    yield [data]
            
            converter.representative_dataset = representative_data_gen
            converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
            converter.inference_input_type = tf.int8
            converter.inference_output_type = tf.int8
        
        tflite_model = converter.convert()
        
        with open(output_path, 'wb') as f:
            f.write(tflite_model)
        
        print(f"Successfully exported {quantization} TFLite model to: {output_path}")

    @staticmethod
    def verify_tflite_model(tflite_path):
        """
        Runs a basic integrity check on the exported TFLite model.
        """
        if not os.path.exists(tflite_path):
            return False
            
        interpreter = tf.lite.Interpreter(model_path=tflite_path)
        interpreter.allocate_tensors()
        
        input_details = interpreter.get_input_details()
        output_details = interpreter.get_output_details()
        
        print(f"Model Input Details: {input_details}")
        print(f"Model Output Details: {output_details}")
        return True

if __name__ == "__main__":
    # Example usage for development testing
    print("ThrowSense Mobile Optimizer v1.0")
    print("Ready to convert .pb / .h5 models to optimized .tflite")

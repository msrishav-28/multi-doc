import torch
import onnx
import numpy as np
from onnxruntime.quantization import quantize_dynamic, QuantType
import tensorrt as trt
from torch2trt import torch2trt
import os
import argparse

def create_dummy_input(model_type, batch_size=1):
    """Create dummy input for model export"""
    if model_type == "layoutlm":
        # LayoutLM input shape
        return torch.randn(batch_size, 3, 224, 224).cuda()
    elif model_type == "yolo":
        # YOLO input shape
        return torch.randn(batch_size, 3, 640, 640).cuda()
    elif model_type == "table":
        # Table transformer input shape
        return torch.randn(batch_size, 3, 512, 512).cuda()
    elif model_type == "chart":
        # Chart model input shape
        return torch.randn(batch_size, 3, 384, 384).cuda()
    elif model_type == "image":
        # BLIP2 input shape
        return torch.randn(batch_size, 3, 224, 224).cuda()
    else:
        raise ValueError(f"Unknown model type: {model_type}")

def export_to_onnx(model, model_type, output_path):
    """Export PyTorch model to ONNX format"""
    print(f"Exporting {model_type} model to ONNX...")
    
    dummy_input = create_dummy_input(model_type)
    
    # Export to ONNX
    torch.onnx.export(
        model,
        dummy_input,
        output_path,
        export_params=True,
        opset_version=16,
        do_constant_folding=True,
        input_names=['input'],
        output_names=['output'],
        dynamic_axes={
            'input': {0: 'batch_size'},
            'output': {0: 'batch_size'}
        }
    )
    
    print(f"Model exported to {output_path}")
    
    # Verify ONNX model
    onnx_model = onnx.load(output_path)
    onnx.checker.check_model(onnx_model)
    print("ONNX model verified successfully")
    
    return output_path

def quantize_onnx_model(onnx_path, output_path):
    """Quantize ONNX model to reduce size and improve inference speed"""
    print(f"Quantizing ONNX model: {onnx_path}")
    
    # Perform dynamic quantization
    quantized_model = quantize_dynamic(
        onnx_path,
        output_path,
        weight_type=QuantType.QUInt8
    )
    
    print(f"Quantized model saved to {output_path}")
    return output_path

def convert_to_tensorrt(model, model_type, output_path):
    """Convert PyTorch model to TensorRT for faster inference"""
    print(f"Converting {model_type} model to TensorRT...")
    
    dummy_input = create_dummy_input(model_type)
    
    # Convert to TensorRT
    trt_model = torch2trt(model, [dummy_input], fp16_mode=True)
    
    # Save TensorRT model
    torch.save(trt_model.state_dict(), output_path)
    
    print(f"TensorRT model saved to {output_path}")
    return trt_model

def optimize_model(model, model_type, output_dir):
    """Optimize model using ONNX and TensorRT"""
    os.makedirs(output_dir, exist_ok=True)
    
    # Export to ONNX
    onnx_path = os.path.join(output_dir, f"{model_type}.onnx")
    export_to_onnx(model, model_type, onnx_path)
    
    # Quantize ONNX model
    quantized_path = os.path.join(output_dir, f"{model_type}_quantized.onnx")
    quantize_onnx_model(onnx_path, quantized_path)
    
    # Convert to TensorRT
    trt_path = os.path.join(output_dir, f"{model_type}_trt.pth")
    trt_model = convert_to_tensorrt(model, model_type, trt_path)
    
    return {
        "onnx": onnx_path,
        "quantized_onnx": quantized_path,
        "tensorrt": trt_path,
        "trt_model": trt_model
    }

def batch_process(model, image_list, batch_size=8):
    """Process images in batches for better throughput"""
    results = []
    
    # Create dataloader
    dataloader = torch.utils.data.DataLoader(
        image_list,
        batch_size=batch_size,
        shuffle=False
    )
    
    # Process batches
    for batch in dataloader:
        batch = batch.cuda()
        
        # Use mixed precision for faster inference
        with torch.cuda.amp.autocast():
            batch_results = model(batch)
            
        results.extend(batch_results)
    
    return results

def main():
    parser = argparse.ArgumentParser(description="Optimize document intelligence models")
    parser.add_argument("--model_type", type=str, required=True, 
                        choices=["layoutlm", "yolo", "table", "chart", "image"],
                        help="Type of model to optimize")
    parser.add_argument("--model_path", type=str, required=True,
                        help="Path to the PyTorch model")
    parser.add_argument("--output_dir", type=str, default="optimized_models",
                        help="Directory to save optimized models")
    
    args = parser.parse_args()
    
    # Load model
    model = torch.load(args.model_path)
    model.eval().cuda()
    
    # Optimize model
    optimized_models = optimize_model(model, args.model_type, args.output_dir)
    
    print(f"Model optimization complete. Files saved to {args.output_dir}")
    print(f"ONNX model: {optimized_models['onnx']}")
    print(f"Quantized ONNX model: {optimized_models['quantized_onnx']}")
    print(f"TensorRT model: {optimized_models['tensorrt']}")

if __name__ == "__main__":
    main()
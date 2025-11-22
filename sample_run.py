import os
import json
import time
from pathlib import Path

def simulate_document_processing(image_path):
    """
    Simulate document processing to demonstrate the system workflow
    
    Args:
        image_path: Path to the image file
        
    Returns:
        Result dictionary
    """
    print(f"Processing document: {image_path}")
    start_time = time.time()
    
    # Simulate processing time
    time.sleep(1)
    
    # Create a sample result
    result = {
        "metadata": {
            "filename": os.path.basename(image_path),
            "processing_time": time.time() - start_time,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        },
        "elements": [
            {
                "id": "elem_001",
                "type": "title",
                "bbox": [100, 50, 400, 30],
                "content": "Document Intelligence System Demo",
                "confidence": 0.98,
                "language": "en"
            },
            {
                "id": "elem_002",
                "type": "text",
                "bbox": [100, 100, 400, 200],
                "content": "This is a demonstration of the document intelligence system. It can detect layout, extract text in multiple languages, and convert elements to structured data.",
                "confidence": 0.95,
                "language": "en"
            },
            {
                "id": "elem_003",
                "type": "table",
                "bbox": [100, 320, 400, 200],
                "content": "Table with 3 rows and 2 columns containing sample data about document processing metrics.",
                "confidence": 0.92
            },
            {
                "id": "elem_004",
                "type": "figure",
                "bbox": [100, 540, 200, 150],
                "content": "A bar chart showing the accuracy of different OCR engines across languages.",
                "confidence": 0.89
            }
        ]
    }
    
    return result

def main():
    # Create sample image path
    os.makedirs("data/input", exist_ok=True)
    os.makedirs("data/output", exist_ok=True)
    
    sample_image_path = "data/input/sample_document.jpg"
    
    # Create a dummy file if it doesn't exist
    if not os.path.exists(sample_image_path):
        with open(sample_image_path, "w") as f:
            f.write("This is a placeholder for a document image")
    
    print("Document Intelligence System Demo")
    print("=================================")
    
    # Process the document
    result = simulate_document_processing(sample_image_path)
    
    # Save the result
    output_path = "data/output/sample_result.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    print(f"\nResult saved to {output_path}")
    print("\nOutput JSON:")
    print(json.dumps(result, indent=2))
    
    print("\nSystem Components:")
    print("- Layout Detection: LayoutLMv3 + YOLOv8")
    print("- OCR: EasyOCR, TrOCR, PaddleOCR")
    print("- Element Processing: TableTransformer, BLIP2, ChartQA")
    print("- Optimization: ONNX export, TensorRT, Mixed Precision")
    
    print("\nTo run the full system with real documents:")
    print("python main.py --mode single --input path/to/image.jpg --output result.json")
    print("python main.py --mode batch --input path/to/images/ --output results/")
    print("python main.py --mode evaluate --input path/to/images/ --output results/ --gt path/to/ground_truth/")
    
    print("\nFor Docker deployment:")
    print("docker-compose up")

if __name__ == "__main__":
    main()
import os
import json
import glob
import argparse
import time
from pathlib import Path
from tqdm import tqdm

from document_intelligence import DocumentIntelligenceSystem
from evaluation import evaluate

def process_single_document(system, image_path, output_path=None):
    """
    Process a single document and save the result
    
    Args:
        system: DocumentIntelligenceSystem instance
        image_path: Path to the image file
        output_path: Path to save the output JSON (optional)
        
    Returns:
        Result dictionary
    """
    print(f"Processing document: {image_path}")
    start_time = time.time()
    
    try:
        result = system.generate_output(image_path)
        processing_time = time.time() - start_time
        print(f"Processing completed in {processing_time:.2f} seconds")
        
        if output_path:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            print(f"Result saved to {output_path}")
            
        return result
    except Exception as e:
        print(f"Error processing document: {e}")
        return None

def batch_process(system, image_paths, output_dir=None):
    """
    Process multiple documents in batch
    
    Args:
        system: DocumentIntelligenceSystem instance
        image_paths: List of paths to image files
        output_dir: Directory to save output JSONs (optional)
        
    Returns:
        List of result dictionaries
    """
    results = []
    
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
    
    total_time = 0
    for i, image_path in enumerate(tqdm(image_paths, desc="Processing documents")):
        start_time = time.time()
        
        try:
            result = system.generate_output(image_path)
            processing_time = time.time() - start_time
            total_time += processing_time
            
            results.append(result)
            
            if output_dir:
                filename = os.path.basename(image_path)
                base_name = os.path.splitext(filename)[0]
                output_path = os.path.join(output_dir, f"{base_name}.json")
                
                with open(output_path, "w", encoding="utf-8") as f:
                    json.dump(result, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error processing {image_path}: {e}")
    
    avg_time = total_time / len(image_paths) if image_paths else 0
    print(f"Batch processing completed. Average time per document: {avg_time:.2f} seconds")
    
    return results

def load_ground_truth(gt_dir):
    """
    Load ground truth data from JSON files
    
    Args:
        gt_dir: Directory containing ground truth JSON files
        
    Returns:
        List of ground truth dictionaries
    """
    gt_files = sorted(glob.glob(os.path.join(gt_dir, "*.json")))
    ground_truth = []
    
    for gt_file in gt_files:
        try:
            with open(gt_file, "r", encoding="utf-8") as f:
                gt_data = json.load(f)
                ground_truth.append(gt_data)
        except Exception as e:
            print(f"Error loading ground truth file {gt_file}: {e}")
    
    return ground_truth

def main():
    parser = argparse.ArgumentParser(description="Document Intelligence System")
    parser.add_argument("--mode", choices=["single", "batch", "evaluate"], default="single",
                        help="Processing mode: single document, batch, or evaluation")
    parser.add_argument("--input", required=True,
                        help="Path to input image file or directory containing images")
    parser.add_argument("--output", default="output",
                        help="Path to output file or directory")
    parser.add_argument("--gt", help="Path to ground truth directory for evaluation")
    parser.add_argument("--gpu", type=int, default=0,
                        help="GPU ID to use (-1 for CPU)")
    parser.add_argument("--batch_size", type=int, default=4,
                        help="Batch size for batch processing")
    parser.add_argument("--optimize", action="store_true",
                        help="Use optimized models (ONNX/TensorRT)")
    
    args = parser.parse_args()
    
    # Initialize system
    print("Initializing Document Intelligence System...")
    system = DocumentIntelligenceSystem(
        gpu_id=args.gpu,
        batch_size=args.batch_size,
        use_optimized=args.optimize
    )
    
    if args.mode == "single":
        # Process single document
        output_path = args.output if args.output.endswith(".json") else os.path.join(args.output, "result.json")
        process_single_document(system, args.input, output_path)
        
    elif args.mode == "batch":
        # Process batch of documents
        if os.path.isdir(args.input):
            image_paths = sorted(glob.glob(os.path.join(args.input, "*.jpg")) + 
                                glob.glob(os.path.join(args.input, "*.png")) +
                                glob.glob(os.path.join(args.input, "*.pdf")))
        else:
            image_paths = [args.input]
            
        batch_process(system, image_paths, args.output)
        
    elif args.mode == "evaluate":
        # Process and evaluate
        if not args.gt:
            print("Ground truth directory must be provided for evaluation mode")
            return
            
        if os.path.isdir(args.input):
            image_paths = sorted(glob.glob(os.path.join(args.input, "*.jpg")) + 
                                glob.glob(os.path.join(args.input, "*.png")) +
                                glob.glob(os.path.join(args.input, "*.pdf")))
        else:
            image_paths = [args.input]
            
        # Process documents
        results = batch_process(system, image_paths, args.output)
        
        # Load ground truth
        ground_truth = load_ground_truth(args.gt)
        
        if len(results) != len(ground_truth):
            print(f"Warning: Number of results ({len(results)}) does not match number of ground truth files ({len(ground_truth)})")
        
        # Calculate metrics
        metrics = evaluate(results, ground_truth)
        
        # Print metrics
        print("\nEvaluation Metrics:")
        print(f"Layout Detection mAP: {metrics['layout_mAP']:.3f}")
        print(f"Text Recognition CER: {metrics['text_CER']:.3f}")
        print(f"Text Recognition WER: {metrics['text_WER']:.3f}")
        print(f"Description Generation BLEU: {metrics['nlg_BLEU']:.3f}")
        print(f"Description Generation BERTScore: {metrics['nlg_BERTScore']:.3f}")
        print(f"Language Detection Accuracy: {metrics['lang_accuracy']:.3f}")
        
        # Save metrics
        metrics_path = os.path.join(args.output, "metrics.json")
        with open(metrics_path, "w") as f:
            json.dump(metrics, f, indent=2)
        print(f"Metrics saved to {metrics_path}")

if __name__ == "__main__":
    main()
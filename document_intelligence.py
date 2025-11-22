import os
import time
import cv2
import torch
import numpy as np
import fasttext
from transformers import (
    AutoModelForVision2Seq,
    TrOCRProcessor,
    Blip2ForConditionalGeneration
)
from ultralytics import YOLO
from easyocr import Reader
from paddleocr import PaddleOCR

class DocumentIntelligenceSystem:
    def __init__(self):
        print("Initializing Document Intelligence System...")
        
        # Layout Detection
        try:
            from layoutlmv3 import LayoutLMv3ForTokenClassification
            self.layout = LayoutLMv3ForTokenClassification.from_pretrained('microsoft/layoutlmv3-large')
        except Exception as e:
            print(f"Error loading LayoutLMv3: {e}")
            self.layout = None
            
        try:
            self.yolo = YOLO('yolov8x.pt')
        except Exception as e:
            print(f"Error loading YOLOv8: {e}")
            self.yolo = None
        
        # Multilingual OCR
        try:
            self.ocr = {
                'default': Reader(['en', 'hi', 'ur', 'ar', 'ne', 'fa']),
                'trocr': TrOCRProcessor.from_pretrained('microsoft/trocr-large'),
                'paddle': PaddleOCR(use_angle_cls=True, lang='ml')
            }
        except Exception as e:
            print(f"Error loading OCR models: {e}")
            self.ocr = {'default': None, 'trocr': None, 'paddle': None}
        
        # Element processors
        try:
            from table_transformer import TableTransformer
            self.table2text = TableTransformer('microsoft/table-transformer-structure')
        except Exception as e:
            print(f"Error loading TableTransformer: {e}")
            self.table2text = None
            
        try:
            self.chart2text = AutoModelForVision2Seq.from_pretrained('chartqa')
        except Exception as e:
            print(f"Error loading ChartQA: {e}")
            self.chart2text = None
            
        try:
            self.image2text = Blip2ForConditionalGeneration.from_pretrained('blip2')
        except Exception as e:
            print(f"Error loading BLIP2: {e}")
            self.image2text = None
            
        try:
            self.lang_detect = fasttext.load_model('lid.176.bin')
        except Exception as e:
            print(f"Error loading FastText language detection: {e}")
            self.lang_detect = None
            
        print("Document Intelligence System initialized.")
        
    def detect_layout(self, image):
        """
        Detect layout elements in the document image
        
        Args:
            image: Path to image or image array
            
        Returns:
            List of detected elements with bounding boxes and classes
        """
        # Load image if path is provided
        if isinstance(image, str):
            img = cv2.imread(image)
        else:
            img = image.copy()
            
        # Preprocess: deskew, denoise, enhance
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        angle = self._determine_skew(gray)
        if abs(angle) > 0.5:
            img = self._rotate_image(img, angle)
        
        # Enhance
        img = cv2.bilateralFilter(img, 9, 75, 75)
        clahe = cv2.createCLAHE(clipLimit=2.0)
        gray = clahe.apply(gray)
        
        # Ensemble detection
        layout_pred = []
        yolo_pred = []
        
        if self.layout is not None:
            layout_pred = self._get_layout_predictions(img)
            
        if self.yolo is not None:
            yolo_pred = self._get_yolo_predictions(img)
        
        # Merge predictions, NMS
        boxes = self._ensemble_boxes([layout_pred, yolo_pred])
        
        # Classes: {0:Background, 1:Text, 2:Title, 3:List, 4:Table, 5:Figure}
        return [{"bbox": [x, y, w, h], "class": cls, "conf": score} for x, y, w, h, cls, score in boxes]
    
    def _determine_skew(self, image):
        """Determine skew angle of the document"""
        # Implementation of skew detection
        # For now returning 0 as placeholder
        return 0
    
    def _rotate_image(self, image, angle):
        """Rotate image by given angle"""
        # Get image dimensions
        h, w = image.shape[:2]
        center = (w // 2, h // 2)
        
        # Calculate rotation matrix
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        
        # Perform rotation
        rotated = cv2.warpAffine(image, M, (w, h), flags=cv2.INTER_CUBIC, 
                                 borderMode=cv2.BORDER_REPLICATE)
        return rotated
    
    def _get_layout_predictions(self, image):
        """Get predictions from LayoutLMv3"""
        # Placeholder for actual implementation
        # Would require proper preprocessing for LayoutLMv3
        return []
    
    def _get_yolo_predictions(self, image):
        """Get predictions from YOLOv8"""
        if self.yolo is None:
            return []
            
        results = self.yolo(image)
        boxes = []
        
        for result in results:
            for box in result.boxes:
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                conf = box.conf[0].item()
                cls = int(box.cls[0].item())
                
                # Convert to x, y, w, h format
                w = x2 - x1
                h = y2 - y1
                
                boxes.append([x1, y1, w, h, cls, conf])
                
        return boxes
    
    def _ensemble_boxes(self, prediction_lists):
        """Combine predictions from multiple models with NMS"""
        all_boxes = []
        
        # Combine all predictions
        for pred_list in prediction_lists:
            all_boxes.extend(pred_list)
            
        if not all_boxes:
            return []
            
        # Convert to numpy array for easier processing
        boxes_array = np.array(all_boxes)
        
        # Apply NMS if we have boxes
        if len(boxes_array) > 0:
            # Extract coordinates and scores
            boxes_coords = boxes_array[:, :4]  # x, y, w, h
            scores = boxes_array[:, 5]
            classes = boxes_array[:, 4]
            
            # Convert to xyxy format for NMS
            xyxy_boxes = np.zeros_like(boxes_coords)
            xyxy_boxes[:, 0] = boxes_coords[:, 0]  # x1
            xyxy_boxes[:, 1] = boxes_coords[:, 1]  # y1
            xyxy_boxes[:, 2] = boxes_coords[:, 0] + boxes_coords[:, 2]  # x2
            xyxy_boxes[:, 3] = boxes_coords[:, 1] + boxes_coords[:, 3]  # y2
            
            # Apply NMS per class
            unique_classes = np.unique(classes)
            final_boxes = []
            
            for cls in unique_classes:
                cls_mask = classes == cls
                cls_boxes = xyxy_boxes[cls_mask]
                cls_scores = scores[cls_mask]
                
                # Skip if no boxes for this class
                if len(cls_boxes) == 0:
                    continue
                    
                # Apply NMS
                indices = self._nms(cls_boxes, cls_scores, 0.5)
                
                # Add to final boxes
                for idx in indices:
                    x1, y1, x2, y2 = cls_boxes[idx]
                    w = x2 - x1
                    h = y2 - y1
                    final_boxes.append([x1, y1, w, h, cls, cls_scores[idx]])
                    
            return final_boxes
        
        return []
    
    def _nms(self, boxes, scores, threshold):
        """Non-maximum suppression"""
        if len(boxes) == 0:
            return []
            
        # Convert to numpy arrays if not already
        if not isinstance(boxes, np.ndarray):
            boxes = np.array(boxes)
        if not isinstance(scores, np.ndarray):
            scores = np.array(scores)
            
        # Get coordinates
        x1 = boxes[:, 0]
        y1 = boxes[:, 1]
        x2 = boxes[:, 2]
        y2 = boxes[:, 3]
        
        # Calculate area
        area = (x2 - x1) * (y2 - y1)
        
        # Sort by score
        indices = np.argsort(scores)[::-1]
        
        keep = []
        while indices.size > 0:
            i = indices[0]
            keep.append(i)
            
            # Calculate IoU
            xx1 = np.maximum(x1[i], x1[indices[1:]])
            yy1 = np.maximum(y1[i], y1[indices[1:]])
            xx2 = np.minimum(x2[i], x2[indices[1:]])
            yy2 = np.minimum(y2[i], y2[indices[1:]])
            
            w = np.maximum(0, xx2 - xx1)
            h = np.maximum(0, yy2 - yy1)
            
            intersection = w * h
            union = area[i] + area[indices[1:]] - intersection
            iou = intersection / (union + 1e-6)
            
            # Keep boxes with IoU less than threshold
            indices = indices[1:][iou < threshold]
            
        return keep
        
    def extract_text(self, image, bbox, element_type):
        """
        Extract text from image region defined by bbox
        
        Args:
            image: Image array or path
            bbox: Bounding box [x, y, w, h]
            element_type: Type of element ('text', 'title', 'list', etc.)
            
        Returns:
            Dictionary with extracted text, language and bbox
        """
        # Load image if path is provided
        if isinstance(image, str):
            img = cv2.imread(image)
        else:
            img = image.copy()
            
        # Crop the region
        x, y, w, h = [int(coord) for coord in bbox]
        crop = img[y:y+h, x:x+w]
        
        if element_type == 'text' or element_type == 'title' or element_type == 'list':
            # Use default OCR first
            if self.ocr['default'] is not None:
                results = self.ocr['default'].readtext(crop)
                text = ' '.join([r[1] for r in results])
                
                # Detect language
                lang = self.detect_language(text)
                
                # Refine with specialized OCR based on detected language
                if lang in ['hi', 'ur', 'ne'] and self.ocr['paddle'] is not None:
                    paddle_results = self.ocr['paddle'].ocr(crop, cls=True)
                    if paddle_results[0]:
                        text = ' '.join([line[1][0] for line in paddle_results[0]])
                elif lang in ['ar', 'fa']:
                    # Use specialized Arabic OCR if available
                    text = self.arabic_ocr(crop) or text
                    
                return {"text": text, "language": lang, "bbox": bbox}
            else:
                return {"text": "", "language": "en", "bbox": bbox}
        else:
            # For non-text elements, return empty text
            return {"text": "", "language": "en", "bbox": bbox}
    
    def detect_language(self, text):
        """
        Detect language of the text
        
        Args:
            text: Text string
            
        Returns:
            ISO language code
        """
        if not text or len(text.strip()) == 0:
            return "en"
            
        if self.lang_detect is None:
            return "en"
            
        try:
            # Get language prediction from fastText
            predictions = self.lang_detect.predict(text.replace('\n', ' '))
            lang_code = predictions[0][0].replace('__label__', '')
            return lang_code
        except Exception as e:
            print(f"Error detecting language: {e}")
            return "en"
    
    def arabic_ocr(self, image):
        """
        Specialized OCR for Arabic script
        
        Args:
            image: Image array
            
        Returns:
            Extracted text
        """
        # This would be implemented with a specialized Arabic OCR
        # For now, we'll use the default OCR
        if self.ocr['default'] is not None:
            results = self.ocr['default'].readtext(image)
            return ' '.join([r[1] for r in results])
        return ""
        
    def process_elements(self, image, layouts):
        """
        Process detected elements and convert them to text
        
        Args:
            image: Image array or path
            layouts: List of layout elements with bboxes and classes
            
        Returns:
            List of processed elements with content
        """
        # Define class names
        CLASS_NAMES = {
            0: "background",
            1: "text",
            2: "title",
            3: "list",
            4: "table",
            5: "figure"
        }
        
        # Load image if path is provided
        if isinstance(image, str):
            img = cv2.imread(image)
        else:
            img = image.copy()
            
        results = []
        for layout in layouts:
            bbox = layout['bbox']
            cls = layout['class']
            element_type = CLASS_NAMES.get(cls, "unknown")
            
            if cls == 4:  # Table
                # Table structure + content to text
                table_img = self._crop_image(img, bbox)
                if self.table2text is not None:
                    try:
                        structure = self.table2text(table_img)
                        text = f"Table with {structure.get('rows', '?')} rows and {structure.get('cols', '?')} columns containing {self._extract_table_content(structure)}"
                    except Exception as e:
                        print(f"Error processing table: {e}")
                        text = "Table content could not be extracted"
                else:
                    text = "Table detected but table processor not available"
                
                results.append({
                    "type": element_type,
                    "bbox": bbox,
                    "content": text,
                    "language": "en"
                })
                
            elif cls == 5:  # Figure/Chart/Map
                fig_img = self._crop_image(img, bbox)
                # Determine if chart, map, or image
                fig_type = self._classify_figure(fig_img)
                
                if fig_type == 'chart' and self.chart2text is not None:
                    try:
                        text = self._generate_chart_description(fig_img)
                    except Exception as e:
                        print(f"Error processing chart: {e}")
                        text = "Chart content could not be extracted"
                elif fig_type == 'map' and self.image2text is not None:
                    try:
                        text = f"Map showing {self._generate_image_description(fig_img, prompt='Describe this map')}"
                    except Exception as e:
                        print(f"Error processing map: {e}")
                        text = "Map content could not be extracted"
                elif self.image2text is not None:
                    try:
                        text = self._generate_image_description(fig_img)
                    except Exception as e:
                        print(f"Error processing image: {e}")
                        text = "Image content could not be extracted"
                else:
                    text = f"{fig_type.capitalize()} detected but processor not available"
                    
                results.append({
                    "type": f"{element_type}_{fig_type}",
                    "bbox": bbox,
                    "content": text,
                    "language": "en"
                })
                
            else:  # Text elements
                text_data = self.extract_text(img, bbox, element_type)
                
                results.append({
                    "type": element_type,
                    "bbox": bbox,
                    "content": text_data['text'],
                    "language": text_data['language']
                })
                
        return results
    
    def _crop_image(self, image, bbox):
        """Crop image using bbox coordinates"""
        x, y, w, h = [int(coord) for coord in bbox]
        return image[y:y+h, x:x+w]
    
    def _extract_table_content(self, structure):
        """Extract summary of table content"""
        # This would extract key information from the table structure
        # For now, return a placeholder
        return "tabular data"
    
    def _classify_figure(self, image):
        """Classify figure as chart, map, or general image"""
        # This would use a classifier to determine the type of figure
        # For now, return a random type for demonstration
        import random
        return random.choice(['chart', 'map', 'image'])
    
    def _generate_chart_description(self, image):
        """Generate description for chart"""
        if self.chart2text is None:
            return "Chart detected"
            
        # This would use the chart2text model to generate a description
        # For now, return a placeholder
        return "A chart showing data trends"
    
    def _generate_image_description(self, image, prompt=None):
        """Generate description for image"""
        if self.image2text is None:
            return "Image detected"
            
        # This would use the image2text model to generate a description
        # For now, return a placeholder
        if prompt and "map" in prompt.lower():
            return "a geographical region with various landmarks and features"
        return "An image showing visual content"
        
    def generate_output(self, image_path):
        """
        Generate structured JSON output for the document
        
        Args:
            image_path: Path to the document image
            
        Returns:
            JSON object with elements and metadata
        """
        start_time = time.time()
        
        # Load image
        image = cv2.imread(image_path)
        if image is None:
            return {"error": f"Could not load image from {image_path}"}
            
        # Detect layout
        layouts = self.detect_layout(image)
        
        # Process elements
        elements = self.process_elements(image, layouts)
        
        # Calculate processing time
        processing_time = time.time() - start_time
        
        # Extract unique languages
        languages = list(set([e['language'] for e in elements if 'language' in e]))
        
        # Generate output JSON
        output = {
            "elements": elements,
            "metadata": {
                "total_elements": len(elements),
                "languages": languages,
                "processing_time": round(processing_time, 2)
            }
        }
        
        return output
import numpy as np


def calculate_iou(box1, box2):
    """
    Calculate IoU between two bounding boxes
    
    Args:
        box1: [x1, y1, w1, h1]
        box2: [x2, y2, w2, h2]
        
    Returns:
        IoU score
    """
    # Convert to [x1, y1, x2, y2] format
    box1_xyxy = [box1[0], box1[1], box1[0] + box1[2], box1[1] + box1[3]]
    box2_xyxy = [box2[0], box2[1], box2[0] + box2[2], box2[1] + box2[3]]
    
    # Calculate intersection area
    x_left = max(box1_xyxy[0], box2_xyxy[0])
    y_top = max(box1_xyxy[1], box2_xyxy[1])
    x_right = min(box1_xyxy[2], box2_xyxy[2])
    y_bottom = min(box1_xyxy[3], box2_xyxy[3])
    
    if x_right < x_left or y_bottom < y_top:
        return 0.0
        
    intersection_area = (x_right - x_left) * (y_bottom - y_top)
    
    # Calculate union area
    box1_area = (box1_xyxy[2] - box1_xyxy[0]) * (box1_xyxy[3] - box1_xyxy[1])
    box2_area = (box2_xyxy[2] - box2_xyxy[0]) * (box2_xyxy[3] - box2_xyxy[1])
    
    union_area = box1_area + box2_area - intersection_area
    
    # Calculate IoU
    iou = intersection_area / union_area
    
    return iou

def calculate_mAP(pred_boxes, gt_boxes, iou_thresh=0.5):
    """
    Calculate mean Average Precision for object detection
    
    Args:
        pred_boxes: List of predicted boxes [x, y, w, h, class, score]
        gt_boxes: List of ground truth boxes [x, y, w, h, class]
        iou_thresh: IoU threshold for a positive detection
        
    Returns:
        mAP score
    """
    # Group boxes by class
    classes = set([box[4] for box in gt_boxes])
    
    ap_per_class = []
    
    for cls in classes:
        # Get ground truth boxes for this class
        gt_class_boxes = [box[:4] for box in gt_boxes if box[4] == cls]
        
        if not gt_class_boxes:
            continue
            
        # Get predicted boxes for this class
        pred_class_boxes = [(box[:4], box[5]) for box in pred_boxes if box[4] == cls]
        
        if not pred_class_boxes:
            ap_per_class.append(0.0)
            continue
            
        # Sort predictions by confidence score (descending)
        pred_class_boxes.sort(key=lambda x: x[1], reverse=True)
        
        # Initialize variables for precision-recall calculation
        tp = np.zeros(len(pred_class_boxes))
        fp = np.zeros(len(pred_class_boxes))
        gt_matched = [False] * len(gt_class_boxes)
        
        # Match predictions to ground truth
        for i, (pred_box, _) in enumerate(pred_class_boxes):
            # Find best matching ground truth box
            best_iou = 0
            best_gt_idx = -1
            
            for j, gt_box in enumerate(gt_class_boxes):
                if gt_matched[j]:
                    continue
                    
                iou = calculate_iou(pred_box, gt_box)
                
                if iou > best_iou:
                    best_iou = iou
                    best_gt_idx = j
            
            # Check if match is good enough
            if best_iou >= iou_thresh and best_gt_idx >= 0:
                tp[i] = 1
                gt_matched[best_gt_idx] = True
            else:
                fp[i] = 1
        
        # Calculate precision and recall
        tp_cumsum = np.cumsum(tp)
        fp_cumsum = np.cumsum(fp)
        
        recalls = tp_cumsum / len(gt_class_boxes)
        precisions = tp_cumsum / (tp_cumsum + fp_cumsum)
        
        # Add sentinel values for AP calculation
        precisions = np.concatenate(([1], precisions))
        recalls = np.concatenate(([0], recalls))
        
        # Calculate AP using 11-point interpolation
        ap = 0
        for t in np.arange(0, 1.1, 0.1):
            if np.sum(recalls >= t) == 0:
                p = 0
            else:
                p = np.max(precisions[recalls >= t])
            ap += p / 11
            
        ap_per_class.append(ap)
    
    # Calculate mAP
    mAP = np.mean(ap_per_class) if ap_per_class else 0.0
    
    return mAP

def CER(pred_text, gt_text):
    """
    Calculate Character Error Rate
    
    Args:
        pred_text: List of predicted text strings
        gt_text: List of ground truth text strings
        
    Returns:
        CER score (lower is better)
    """
    total_chars = 0
    total_edits = 0
    
    for p, g in zip(pred_text, gt_text, strict=False):
        # Calculate edit distance
        d = levenshtein_distance(p, g)
        total_edits += d
        total_chars += len(g)
    
    if total_chars == 0:
        return 0.0
        
    return total_edits / total_chars

def WER(pred_text, gt_text):
    """
    Calculate Word Error Rate
    
    Args:
        pred_text: List of predicted text strings
        gt_text: List of ground truth text strings
        
    Returns:
        WER score (lower is better)
    """
    total_words = 0
    total_edits = 0
    
    for p, g in zip(pred_text, gt_text, strict=False):
        # Split into words
        p_words = p.split()
        g_words = g.split()
        
        # Calculate edit distance
        d = levenshtein_distance(p_words, g_words)
        total_edits += d
        total_words += len(g_words)
    
    if total_words == 0:
        return 0.0
        
    return total_edits / total_words

def levenshtein_distance(s1, s2):
    """
    Calculate Levenshtein distance between two sequences
    
    Args:
        s1: First sequence
        s2: Second sequence
        
    Returns:
        Edit distance
    """
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)
        
    if len(s2) == 0:
        return len(s1)
        
    previous_row = range(len(s2) + 1)
    
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row
        
    return previous_row[-1]

def bert_score(pred_desc, gt_desc, model_name="bert-base-uncased"):
    """
    Calculate BERTScore for text similarity
    
    Args:
        pred_desc: List of predicted descriptions
        gt_desc: List of ground truth descriptions
        model_name: BERT model to use
        
    Returns:
        BERTScore (F1)
    """
    try:
        import torch
        import torch.nn.functional as F
        from transformers import AutoModel, AutoTokenizer
    except ImportError as exc:
        raise RuntimeError(
            "BERTScore evaluation requires the optional torch and transformers dependencies."
        ) from exc

    # Load model and tokenizer
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModel.from_pretrained(model_name)
    
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    model.eval()
    
    f1_scores = []
    
    for p, g in zip(pred_desc, gt_desc, strict=False):
        # Tokenize
        p_tokens = tokenizer(p, return_tensors="pt", padding=True, truncation=True)
        g_tokens = tokenizer(g, return_tensors="pt", padding=True, truncation=True)
        
        # Move to device
        p_tokens = {k: v.to(device) for k, v in p_tokens.items()}
        g_tokens = {k: v.to(device) for k, v in g_tokens.items()}
        
        # Get embeddings
        with torch.no_grad():
            p_outputs = model(**p_tokens)
            g_outputs = model(**g_tokens)
            
        # Get token embeddings
        p_embeds = p_outputs.last_hidden_state
        g_embeds = g_outputs.last_hidden_state
        
        # Normalize embeddings
        p_embeds = F.normalize(p_embeds, p=2, dim=2)
        g_embeds = F.normalize(g_embeds, p=2, dim=2)
        
        # Calculate similarity matrix
        sim_matrix = torch.matmul(p_embeds, g_embeds.transpose(1, 2))
        
        # Get precision and recall
        p_mask = p_tokens["attention_mask"].bool()
        g_mask = g_tokens["attention_mask"].bool()
        
        precision = sim_matrix.max(dim=2)[0]
        recall = sim_matrix.max(dim=1)[0]
        
        # Apply masks
        precision = precision * p_mask
        recall = recall * g_mask.transpose(0, 1)
        
        # Calculate F1
        precision_sum = precision.sum(dim=1)
        precision_len = p_mask.sum(dim=1).float()
        
        recall_sum = recall.sum(dim=1)
        recall_len = g_mask.sum(dim=1).float()
        
        precision_score = (precision_sum / precision_len).mean().item()
        recall_score = (recall_sum / recall_len).mean().item()
        
        f1 = 2 * precision_score * recall_score / (precision_score + recall_score)
        f1_scores.append(f1)
    
    return np.mean(f1_scores)

def evaluate(predictions, ground_truth):
    """
    Evaluate document intelligence system
    
    Args:
        predictions: List of prediction dictionaries
        ground_truth: List of ground truth dictionaries
        
    Returns:
        Dictionary of evaluation metrics
    """
    try:
        import sacrebleu
        from sklearn.metrics import accuracy_score
    except ImportError as exc:
        raise RuntimeError(
            "Full evaluation requires optional dependencies: sacrebleu and scikit-learn."
        ) from exc

    # Extract boxes, text, descriptions, and languages
    pred_boxes = []
    gt_boxes = []
    pred_text = []
    gt_text = []
    pred_desc = []
    gt_desc = []
    pred_lang = []
    gt_lang = []
    
    for pred, gt in zip(predictions, ground_truth, strict=False):
        # Extract boxes
        for p_elem in pred["elements"]:
            if "bbox" in p_elem and "type" in p_elem:
                bbox = p_elem["bbox"]
                cls = {"text": 1, "title": 2, "list": 3, "table": 4, "figure": 5}.get(p_elem["type"], 0)
                score = p_elem.get("conf", 1.0)
                pred_boxes.append(bbox + [cls, score])
                
                # Extract text
                if "content" in p_elem and cls in [1, 2, 3]:
                    pred_text.append(p_elem["content"])
                    
                # Extract descriptions
                if "content" in p_elem and cls in [4, 5]:
                    pred_desc.append(p_elem["content"])
                    
                # Extract languages
                if "language" in p_elem:
                    pred_lang.append(p_elem["language"])
        
        # Extract ground truth
        for gt_elem in gt["elements"]:
            if "bbox" in gt_elem and "type" in gt_elem:
                bbox = gt_elem["bbox"]
                cls = {"text": 1, "title": 2, "list": 3, "table": 4, "figure": 5}.get(gt_elem["type"], 0)
                gt_boxes.append(bbox + [cls])
                
                # Extract text
                if "content" in gt_elem and cls in [1, 2, 3]:
                    gt_text.append(gt_elem["content"])
                    
                # Extract descriptions
                if "content" in gt_elem and cls in [4, 5]:
                    gt_desc.append(gt_elem["content"])
                    
                # Extract languages
                if "language" in gt_elem:
                    gt_lang.append(gt_elem["language"])
    
    # Calculate metrics
    metrics = {
        'layout_mAP': calculate_mAP(pred_boxes, gt_boxes, iou_thresh=0.5),
        'text_CER': CER(pred_text, gt_text),
        'text_WER': WER(pred_text, gt_text),
        'nlg_BLEU': sacrebleu.corpus_bleu(pred_desc, [gt_desc]).score,
        'nlg_BERTScore': bert_score(pred_desc, gt_desc),
        'lang_accuracy': accuracy_score(pred_lang, gt_lang) if pred_lang and gt_lang else 0.0
    }
    
    return metrics

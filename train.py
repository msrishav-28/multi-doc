import os
import torch
import numpy as np
from torch.utils.data import DataLoader, Dataset
from transformers import AdamW, get_linear_schedule_with_warmup
import albumentations as A
from tqdm import tqdm
import json
import cv2

class DocumentDataset(Dataset):
    """Dataset for document layout and element detection"""
    def __init__(self, data_dir, dataset_names, transform=None):
        self.data_dir = data_dir
        self.transform = transform
        self.samples = []
        
        # Load datasets
        for dataset_name in dataset_names:
            dataset_path = os.path.join(data_dir, dataset_name)
            if os.path.exists(dataset_path):
                self._load_dataset(dataset_path, dataset_name)
            else:
                print(f"Warning: Dataset path {dataset_path} not found")
    
    def _load_dataset(self, dataset_path, dataset_name):
        """Load dataset from path"""
        if dataset_name == 'DocLayNet':
            self._load_doclaynet(dataset_path)
        elif dataset_name == 'PubLayNet':
            self._load_publaynet(dataset_path)
        elif dataset_name == 'FUNSD':
            self._load_funsd(dataset_path)
        elif dataset_name == 'SROIE':
            self._load_sroie(dataset_path)
        else:
            print(f"Warning: Unknown dataset {dataset_name}")
    
    def _load_doclaynet(self, path):
        """Load DocLayNet dataset"""
        annotations_path = os.path.join(path, 'annotations')
        images_path = os.path.join(path, 'images')
        
        if not os.path.exists(annotations_path) or not os.path.exists(images_path):
            print(f"Warning: DocLayNet paths not found")
            return
            
        # Load annotations
        for filename in os.listdir(annotations_path):
            if filename.endswith('.json'):
                with open(os.path.join(annotations_path, filename), 'r') as f:
                    annotation = json.load(f)
                    
                image_id = annotation.get('image_id', '')
                image_path = os.path.join(images_path, f"{image_id}.jpg")
                
                if os.path.exists(image_path):
                    boxes = []
                    classes = []
                    
                    for obj in annotation.get('objects', []):
                        bbox = obj.get('bbox', [])
                        category = obj.get('category', '')
                        
                        if bbox and category:
                            boxes.append(bbox)
                            classes.append(self._map_doclaynet_category(category))
                    
                    if boxes and classes:
                        self.samples.append({
                            'image_path': image_path,
                            'boxes': boxes,
                            'classes': classes
                        })
    
    def _map_doclaynet_category(self, category):
        """Map DocLayNet category to our class index"""
        category_map = {
            'text': 1,
            'title': 2,
            'list': 3,
            'table': 4,
            'figure': 5
        }
        return category_map.get(category.lower(), 0)
    
    def _load_publaynet(self, path):
        """Load PubLayNet dataset"""
        # Similar implementation as DocLayNet but for PubLayNet format
        pass
    
    def _load_funsd(self, path):
        """Load FUNSD dataset"""
        # Implementation for FUNSD format
        pass
    
    def _load_sroie(self, path):
        """Load SROIE dataset"""
        # Implementation for SROIE format
        pass
    
    def __len__(self):
        return len(self.samples)
    
    def __getitem__(self, idx):
        sample = self.samples[idx]
        
        # Load image
        image = cv2.imread(sample['image_path'])
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        boxes = np.array(sample['boxes'])
        classes = np.array(sample['classes'])
        
        # Apply transformations
        if self.transform:
            transformed = self.transform(image=image, bboxes=boxes, class_labels=classes)
            image = transformed['image']
            boxes = transformed['bboxes']
            classes = transformed['class_labels']
        
        # Convert to tensors
        image = torch.tensor(image, dtype=torch.float32).permute(2, 0, 1)
        boxes = torch.tensor(boxes, dtype=torch.float32)
        classes = torch.tensor(classes, dtype=torch.long)
        
        return {
            'image': image,
            'boxes': boxes,
            'classes': classes
        }

class Trainer:
    """Trainer for document intelligence models"""
    def __init__(self, model, config):
        self.model = model
        self.config = config
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.model.to(self.device)
        
        # Set up optimizer
        self.optimizer = AdamW(
            self.model.parameters(),
            lr=config.get('lr', 5e-5),
            weight_decay=config.get('weight_decay', 0.01)
        )
        
        # Early stopping
        self.best_val_loss = float('inf')
        self.patience_counter = 0
        self.early_stopping_patience = config.get('early_stopping', 10)
    
    def train(self, datasets, transform=None):
        """Train the model"""
        # Create datasets
        data_dir = os.path.join(os.getcwd(), 'datasets')
        train_dataset = DocumentDataset(data_dir, datasets, transform)
        
        # Create data loaders
        train_loader = DataLoader(
            train_dataset,
            batch_size=self.config.get('batch_size', 16),
            shuffle=True,
            num_workers=4
        )
        
        # Set up scheduler
        total_steps = len(train_loader) * self.config.get('epochs', 50)
        scheduler = get_linear_schedule_with_warmup(
            self.optimizer,
            num_warmup_steps=int(0.1 * total_steps),
            num_training_steps=total_steps
        )
        
        # Training loop
        for epoch in range(self.config.get('epochs', 50)):
            self.model.train()
            train_loss = 0
            
            progress_bar = tqdm(train_loader, desc=f"Epoch {epoch+1}")
            for batch in progress_bar:
                # Move batch to device
                images = batch['image'].to(self.device)
                boxes = batch['boxes'].to(self.device)
                classes = batch['classes'].to(self.device)
                
                # Forward pass
                self.optimizer.zero_grad()
                
                # Use mixed precision if enabled
                if self.config.get('mixed_precision', True):
                    with torch.cuda.amp.autocast():
                        outputs = self.model(images, boxes=boxes, labels=classes)
                        loss = outputs.loss
                else:
                    outputs = self.model(images, boxes=boxes, labels=classes)
                    loss = outputs.loss
                
                # Backward pass
                loss.backward()
                self.optimizer.step()
                scheduler.step()
                
                train_loss += loss.item()
                progress_bar.set_postfix({'loss': loss.item()})
            
            # Calculate average loss
            avg_train_loss = train_loss / len(train_loader)
            print(f"Epoch {epoch+1} - Train Loss: {avg_train_loss:.4f}")
            
            # Validation (would be implemented here)
            val_loss = self.validate()
            
            # Early stopping
            if val_loss < self.best_val_loss:
                self.best_val_loss = val_loss
                self.patience_counter = 0
                
                # Save best model
                torch.save(self.model.state_dict(), 'best_model.pt')
                print(f"Saved best model with validation loss: {val_loss:.4f}")
            else:
                self.patience_counter += 1
                if self.patience_counter >= self.early_stopping_patience:
                    print(f"Early stopping triggered after {epoch+1} epochs")
                    break
    
    def validate(self):
        """Validate the model"""
        # This would be implemented with a validation dataset
        # For now, return a placeholder value
        return 0.5

def load_datasets(dataset_names):
    """Load datasets for training"""
    print(f"Loading datasets: {dataset_names}")
    return dataset_names

def main():
    # Define augmentation pipeline
    transform = A.Compose([
        A.Rotate(limit=45, p=0.5),
        A.GaussNoise(p=0.2),
        A.RandomBrightnessContrast(p=0.3),
        A.Perspective(p=0.2),
        A.OneOf([
            A.Blur(blur_limit=3, p=1.0),
            A.MedianBlur(blur_limit=3, p=1.0),
            A.GaussianBlur(blur_limit=3, p=1.0)
        ], p=0.2)
    ], bbox_params=A.BboxParams(format='coco', label_fields=['class_labels']))
    
    # Training config
    config = {
        'model': 'layoutlmv3-large',
        'epochs': 50,
        'batch_size': 16,
        'optimizer': 'AdamW',
        'lr': 5e-5,
        'scheduler': 'cosine',
        'mixed_precision': True,
        'early_stopping': 10
    }
    
    # Load datasets
    datasets = load_datasets(['DocLayNet', 'PubLayNet', 'FUNSD', 'SROIE'])
    
    # Initialize model (placeholder)
    # In a real implementation, you would load the actual model
    model = torch.nn.Module()
    
    # Initialize trainer
    trainer = Trainer(model, config)
    
    # Train model
    trainer.train(datasets, transform)

if __name__ == "__main__":
    main()
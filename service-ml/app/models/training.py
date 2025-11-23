from app.config import settings
from app.models.cnn_model import Model_CNN

import torch
from torch import nn
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
from PIL import Image

import numpy as np

import os
import math
from pathlib import Path
from typing import Tuple



IMAGES_TRAIN = settings.IMAGES_TRAIN
IMAGES_TEST = settings.IMAGES_TEST
IMAGES_VALIDATION = settings.IMAGES_VALIDATION

LEARNING_RATE = settings.LEARNING_RATE
BATCH_SIZE = settings.BATCH_SIZE
NOMBRE_EPOQUE = settings.NOMBRE_EPOQUE
PATIENCE = settings.EARLY_STOPPING


IMAGE_SIZE = settings.TAILLE_IMAGE

CHANNELS = settings.CHANNELS

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
MODEL_DIR = settings.BASE_DIR / "models"
BEST_MODEL_PATH = MODEL_DIR / "best_model.pt"


class ImageDataset(Dataset):
    
    def __init__(self, dossier: Path, image_size: int= IMAGE_SIZE, transform=None):
        self.dossier = Path(dossier)
        self.fichiers = sorted([p for p in self.dossier.glob("*.png")])
        self.transform = transform
        self.image_size = image_size
        
    def __len__(self):
        return len(self.fichiers)
    
    def nom_filename(slef, path:Path):
        nom = path.stem
        parts = nom.split("_")
        
        try:
            label = int(parts[-1])
        except Exception:
            label = 0
        return label
    
    def __getitem__(self, index):
        
        p = self.fichiers[index]
        img = Image.open(p).convert("RGB")
        
        if self.transform:
            img = self.transform(img)
        else:
            img = img.resize((self.image_size, self.image_size))
            arr = np.array(img).astype(np.float32) / 255.0 
            arr = np.transpose(arr, (2, 0, 1))
            img = torch.tensor(arr, dtype=torch.float32)
        
        label = self.nom_filename(p)
        return img, label   
    
    
def dataloaders(train_dir:Path, val_dir:Path, test_dir:Path, bath_size: int):
    
    train_transform = transforms.Compose(
		[
			transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
			transforms.RandomHorizontalFlip(p=0.5),
			transforms.RandomRotation(10),
			transforms.ToTensor(),
		]
	)
    
    evaluation_transform = transforms.Compose([
		transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
		transforms.ToTensor(),
	]) 
    
    train_ds = ImageDataset(train_dir, image_size=IMAGE_SIZE, transform=train_transform)
    val_ds = ImageDataset(val_dir, image_size=IMAGE_SIZE, transform=evaluation_transform)
    test_ds = ImageDataset(test_dir, image_size=IMAGE_SIZE, transform=evaluation_transform)
    
    train_loader = DataLoader(train_ds, batch_size=bath_size, shuffle=True, num_workers=2, pin_memory=True)
    val_loader = DataLoader(val_ds, batch_size=bath_size, shuffle=False, num_workers=1, pin_memory=True)  
    test_loader = DataLoader(test_ds, batch_size=bath_size, shuffle=False, num_workers=1, pin_memory=True)   
    
    return train_loader, val_loader, test_loader


def accuracy(logits: torch.Tensor, labels:torch.Tensor):
    preds = torch.argmax(logits, dim=1)
    correct = (preds == labels).sum().item()
    return correct / labels.size(0)

def boucle_entrainement(model, optimizer, criterion, train_loader, device):
    model.train()
    running_loss = 0.0
    running_acc = 0.0
    
    n = 0
    
    for xb, yb in train_loader:
        xb = xb.to(device)
        yb = yb.to(device, dtype=torch.long)
        
        optimizer.zero_grad()
        out = model(xb)
        loss = criterion(out, yb)
        loss.backward()
        optimizer.step()
        
        running_loss += loss.item() * xb.size(0)
        running_acc += accuracy(out, yb) * xb.size(0)
        
        n += xb.size(0)
        
    return running_loss / n if n else 0.0, running_acc / n if n else 0.0


def boucle_evaluation(model, criterion, val_loader, device):
    model.eval()
    running_loss = 0.0
    running_acc_count = 0.0
    n = 0
    
    with torch.no_grad():
        for xb, yb in val_loader:
            xb = xb.to(device)
            yb = yb.to(device, dtype=torch.long)
            
            out = model(xb)
            loss = criterion(out, yb)
            
            running_loss += loss.item() * xb.size(0)
            running_acc_count += (torch.argmax(out, dim=1) == yb).sum().item()
            
            n += xb.size(0)
    return (running_loss / n) if n else 0.0, (running_acc_count / n) if n else 0.0
            
def entrainement(
	train_dir: Path = IMAGES_TRAIN,
	val_dir: Path = IMAGES_VALIDATION,
	test_dir: Path = IMAGES_TEST,
	lr : float = LEARNING_RATE,
	batch_size : int = BATCH_SIZE,
	n_epochs: int = NOMBRE_EPOQUE,
	patience : int =PATIENCE
    )  :
    
    train_loader, val_loader, test_loader = dataloaders(train_dir, val_dir, test_dir, batch_size)  
    
    model = Model_CNN().to(DEVICE)  
    
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    criterion = nn.CrossEntropyLoss()
    
    best_val_loss = float("inf")
    best_val_acc = 0.0
    n_epochs_no_improve = 0
    
    
    for epoch in range(1, n_epochs + 1):
        train_loss, train_acc = boucle_entrainement(model, optimizer, criterion, train_loader, DEVICE)
        val_loss, val_acc = boucle_evaluation(model, criterion, val_loader, DEVICE)
        
        
        print(f"[epoch {epoch} / {n_epochs}] train_loss={train_loss:.4f} train_acc={train_acc:.4f}  val_loss={val_loss:.4f} val_acc={val_acc:.4f}")
        
        
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            best_val_acc = val_acc
            n_epochs_no_improve = 0
            
            torch.save({
				"models_stae_dict": model.state_dict(),
				"optimizer_state_dict": optimizer.state_dict(),
				"epoch": epoch,
				"val_loss": val_loss
			}, BEST_MODEL_PATH)
            
        else:
            n_epochs_no_improve += 1
            
            
        if n_epochs_no_improve >= patience:
            print(f"[info] Arret precoce(patience={patience})")
            break
        
    test_loss, test_acc = boucle_evaluation(model, criterion, test_loader, DEVICE)
    
    if BEST_MODEL_PATH.exists():
        checkpoint = torch.load(BEST_MODEL_PATH, map_location=DEVICE)
        model.load_state_dict(checkpoint["models_stae_dict"])

    metrics = {
        "val_loss": round(best_val_loss, 4),
        "val_accuracy": round(best_val_acc, 4),
        "test_accuracy": round(test_acc, 4)
    }
    
    return model, metrics

if __name__ == "__main__":
    entrainement()
import os
import threading
import torch
from transformers import AutoImageProcessor, AutoModelForImageClassification

MODEL_ID = "theusamaaslam/vit-Large-nsfw-detector"

_model = None
_processor = None
_device = None
_lock = threading.Lock()

def get_model():
    global _model, _processor, _device

    if _model is None:
        with _lock:
            if _model is None:
                _device = "cuda" if torch.cuda.is_available() else "cpu"
                _processor = AutoImageProcessor.from_pretrained(MODEL_ID)
                _model = AutoModelForImageClassification.from_pretrained(MODEL_ID)
                _model.eval()
                _model.to(_device)
    return _processor, _model, _device
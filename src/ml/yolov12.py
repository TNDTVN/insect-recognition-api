from pathlib import Path
import torch

class YOLOv12Model:
    def __init__(self, model_path: str, device: str = 'cpu'):
        self.device = device
        self.model = self.load_model(model_path)

    def load_model(self, model_path: str):
        model = torch.hub.load('ultralytics/yolov5', 'custom', path=model_path, force_reload=True)
        model.to(self.device)
        return model

    def predict(self, image_path: str):
        img = self.load_image(image_path)
        results = self.model(img)
        return results

    def load_image(self, image_path: str):
        img = Path(image_path)
        if not img.exists():
            raise FileNotFoundError(f"Image not found: {image_path}")
        return img

    def get_labels(self, labels_path: str):
        with open(labels_path, 'r') as f:
            labels = f.read().splitlines()
        return labels

# Example usage:
# model = YOLOv12Model('path/to/yolov12.pt')
# predictions = model.predict('path/to/image.jpg')
# labels = model.get_labels('path/to/labels.txt')
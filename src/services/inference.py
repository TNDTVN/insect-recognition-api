from fastapi import UploadFile
from typing import List
import cv2
import numpy as np
from src.ml.yolov12 import YOLOv12
from schemas.user_profile import InsectDetectionResult


class InferenceService:
    def __init__(self, model_path: str):
        self.model = YOLOv12(model_path)

    def predict(self, image: UploadFile) -> List[InsectDetectionResult]:
        # Read the image file
        image_data = np.fromstring(image.file.read(), np.uint8)
        image = cv2.imdecode(image_data, cv2.IMREAD_COLOR)

        # Perform inference
        results = self.model.predict(image)

        # Process results into a list of InsectDetectionResult
        detection_results = []
        for result in results:
            detection_results.append(InsectDetectionResult(
                species=result['species'],
                confidence=result['confidence'],
                bbox=result['bbox']
            ))

        return detection_results

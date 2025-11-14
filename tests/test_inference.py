from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_inference_endpoint():
    # Assuming the inference endpoint is defined at /inference
    response = client.post("/inference", files={"file": ("test_image.jpg", open("tests/test_image.jpg", "rb"))})
    assert response.status_code == 200
    assert "predictions" in response.json()

def test_inference_invalid_file():
    response = client.post("/inference", files={"file": ("invalid_file.txt", open("tests/invalid_file.txt", "rb"))})
    assert response.status_code == 400
    assert response.json() == {"detail": "Invalid file type"}
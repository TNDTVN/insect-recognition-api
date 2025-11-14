from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}

def test_upload_insect_image():
    with open("tests/test_image.jpg", "rb") as image_file:
        response = client.post("/insects/upload", files={"file": image_file})
    assert response.status_code == 200
    assert "species" in response.json()  # Assuming the response contains the detected species

def test_invalid_image_upload():
    response = client.post("/insects/upload", files={"file": ("test.txt", "not an image")})
    assert response.status_code == 400
    assert response.json() == {"detail": "Invalid image format."}  # Assuming this is the error message for invalid format
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_unknown_order_returns_404():
    response = client.patch("/orders/9999", params={"status": "accepted"})
    assert response.status_code == 404
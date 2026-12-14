from fastapi.testclient import TestClient
from main import app
import sqlite3
import pytest
import main
client = TestClient(app)

@pytest.fixture
def test_db(tmp_path, monkeypatch):
    path = tmp_path / "test.db"
    monkeypatch.setattr(main, "DB_PATH", str(path))

    conn = sqlite3.connect(str(path))
    conn.execute("""
    CREATE TABLE restaurants(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    lat REAL NOT NULL,
    lng REAL NOT NULL,
    offer TEXT
    )
    """)

    conn.execute(
        "INSERT INTO restaurants (name, lat, lng, offer) VALUES (?, ?, ?, ?)",
        ("Test Diner", 33.75, -84.39, "FREE fries")
    )

    conn.execute("""
        CREATE TABLE orders(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        restaurant_id INTEGER NOT NULL REFERENCES restaurants(id),
        customer_name TEXT NOT NULL,
        item TEXT NOT NULL,
        price_cents INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'placed'
            CHECK (status IN ('placed', 'accepted', 'preparing', 'ready', 'picked_up', 'cancelled')),
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP            

    )
    """)

    conn.commit()
    conn.close()

def test_invalid_restaurant(test_db):
    order = client.post("/orders", json={"restaurant_id": 100, "customer_name": "pytest", "item": "Chicken", "price_cents": 20})
    assert order.status_code == 404

def test_invalid_status(test_db):
    order = client.post("/orders", json={"restaurant_id": 1, "customer_name": "pytest", "item": "Chicken", "price_cents": 20})
    assert order.status_code == 200
    order_id = order.json()["id"]
    update_order = client.patch(f"/orders/{order_id}", params={"status": "banana"})
    assert update_order.status_code == 400

def test_unknown_order_returns_404(test_db):
    response = client.patch("/orders/9999", params={"status": "accepted"})
    assert response.status_code == 404

def test_skip_a_step_returns_400(test_db):
    order = client.post("/orders", json={"restaurant_id": 1, "customer_name": "pytest", "item": "Chicken", "price_cents": 20})
    assert order.status_code == 200
    order_id = order.json()["id"]
    update_order = client.patch(f"/orders/{order_id}", params={"status": "picked_up"})
    assert update_order.status_code == 400

def test_gaurd_3(test_db):
    order = client.post("/orders", json={"restaurant_id": 1, "customer_name": "pytest", "item": "Chicken", "price_cents": 20})
    assert order.status_code == 200
    order_id = order.json()["id"]
    order_accepted = move(order_id, "accepted")
    assert order_accepted.status_code == 200
    order_preparing = order_accepted = move(order_id, "preparing")
    assert order_preparing.status_code == 200
    order_ready = order_accepted = move(order_id, "ready")
    assert order_ready.status_code == 200
    order_cancelled = order_accepted = move(order_id, "cancelled")
    assert order_cancelled.status_code == 400

def test_happy_path(test_db):
    order = client.post("/orders", json={"restaurant_id": 1, "customer_name": "pytest", "item": "Chicken", "price_cents": 20})
    assert order.status_code == 200
    order_id = order.json()["id"]

    for step in ["accepted", "preparing", "ready", "picked_up"]:
        response = move(order_id, step)
        assert response.status_code == 200
        assert response.json()["status"] == step

    orders = client.get("/orders").json()
    assert client.get("/orders").json()[0]["status"] == "picked_up"

def test_regression(test_db):
    order = client.post("/orders", json={"restaurant_id": 1, "customer_name": "pytest", "item": "Chicken", "price_cents": 20})
    assert order.status_code == 200
    order_id = order.json()["id"]
    response = move(order_id, "cancelled")
    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
    response = move(order_id, "accepted")
    assert response.status_code == 400
    assert response.json()["detail"] == "Terminal status"

    orders = client.get("/orders").json()
    assert orders[0]["status"] == "cancelled"

def test_blank_values(test_db):
    order = client.post("/orders", json={"restaurant_id": 1, "customer_name": "Test", "item": "Chicken", "price_cents": 20})
    assert order.status_code == 422

def move(order_id, status):
    return client.patch(f"/orders/{order_id}", params={"status": status})
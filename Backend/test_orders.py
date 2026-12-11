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
        price_cents INTEGER NOT NULL
        status TEXT NOT NULL DEFAULT 'placed'
            CHECK (status IN ('placed', 'accepted', 'preparing', 'ready', 'picked_up', 'cancelled')),
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP            

    )
    """)

    conn.commit()
    conn.close()

def test_unknown_order_returns_404():
    response = client.patch("/orders/9999", params={"status": "accepted"})
    assert response.status_code == 404
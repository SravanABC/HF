import sqlite3

conn = sqlite3.connect("restaurants.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS orders (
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

cur.execute("DELETE FROM orders")

rows = [
    (1, "User1", "Cheese Burger", 1080, "placed"),
    (2, "User2", "Egg Burger", 580, "ready"),
    (1, "User3", "Pasta", 680, "picked_up")
]

cur.executemany(
            "INSERT INTO orders (restaurant_id, customer_name, item, price_cents) VALUES (?, ?, ?, ?)",
        (o.restaurant_id, o.customer_name, o.item, o.price_cents)
        )

conn.commit()
conn.close()
print("Seeded", len(rows), "orders")
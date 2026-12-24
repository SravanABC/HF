import math
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI
import sqlite3
from pydantic import BaseModel, Field
from fastapi import HTTPException
import os
import psycopg
from psycopg.rows import dict_row

DB_PATH = "restaurants.db"


def get_conn():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)


# Manage Restaurant API
class RestaurantIn(BaseModel):
    name: str
    lat: float
    lng: float
    offer: str | None = None


app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Need to replace "*" for Prod with allowed domains
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/restaurants")
def add_restaurant(r: RestaurantIn):
    # conn = sqlite3.connect(DB_PATH)
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO restaurants (name, lat, lng, offer) VALUES (%s, %s, %s, %s) RETURNING id",
            (r.name, r.lat, r.lng, r.offer),
        ).fetchone()
    # conn.commit()
    # new_id = cur.lastrowid
    new_id = cur["id"]
    # conn.close()
    return {"id": new_id, "name": r.name}


@app.delete("/restaurants/{restaurant_id}")
def delete_restaurant(restaurant_id: int):
    # conn = sqlite3.connect(DB_PATH)
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM restaurants WHERE id = %s", (restaurant_id,))
        deleted = cur.rowcount
    # conn.commit()
    # deleted = cur.rowcount
    # conn.close()

    if deleted == 0:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    return {"deleted": restaurant_id}


@app.get("/")
def read_root():
    return {"message": "Exit Ahead API is running"}


# Manage orders API
class OrdersIn(BaseModel):
    restaurant_id: int
    customer_name: str = Field(min_length=1)
    item: str = Field(min_length=1)
    price_cents: int


@app.post("/orders")
def add_order(o: OrdersIn):
    # conn = sqlite3.connect(DB_PATH)

    with get_conn() as conn:
        row = conn.execute(
            "SELECT id from restaurants WHERE id=%s", (o.restaurant_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Restaurant not found")

        cur = conn.execute(
            "INSERT INTO orders (restaurant_id, customer_name, item, price_cents) VALUES (%s, %s, %s, %s) RETURNING id",
            (o.restaurant_id, o.customer_name, o.item, o.price_cents),
        ).fetchone()
        # conn.commit()
        # order_id = cur.lastrowid
        order_id = cur["id"]
        # conn.close()
    return {"id": order_id, "customer": o.customer_name}


@app.get("/orders")
def get_orders():
    # conn = sqlite3.connect(DB_PATH)

    with get_conn() as conn:
        # conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    # conn.close()

    # orders = [dict(row) for row in rows]
    orders = rows
    return orders


@app.patch("/orders/{order_id}")
def patch_orders(order_id: int, status: str):
    # conn = sqlite3.connect(DB_PATH)
    # conn.row_factory = sqlite3.Row
    with get_conn() as conn:
        flow = ["placed", "accepted", "preparing", "ready", "picked_up"]
        exist = conn.execute(
            "SELECT status FROM orders WHERE id = %s", (order_id,)
        ).fetchone()

        if exist is None:
            # conn.close()
            raise HTTPException(status_code=404, detail="Order not found")
        # exist_str = exist[0]
        exist_str = exist["status"]

        # flow[(flow.index(exist[0])+1)] != status
        if status != "cancelled" and status not in flow:
            # conn.close()
            raise HTTPException(status_code=400, detail="Invalid status")

        if exist_str == "picked_up" or exist_str == "cancelled":
            # conn.close()
            raise HTTPException(status_code=400, detail="Terminal status")

        if status == "cancelled" and exist_str not in ("placed", "accepted"):
            # conn.close()
            raise HTTPException(
                status_code=400,
                detail="Allowed only when current is 'placed' or 'accepted'",
            )

        next_step = flow[(flow.index(exist_str) + 1)]
        if status != "cancelled" and status != next_step:
            # conn.close()
            raise HTTPException(
                status_code=400, detail="Status must be the next in the flow"
            )

        cur = conn.execute(
            "UPDATE orders SET status = %s WHERE id = %s", (status, order_id)
        )
        # conn.commit()
        # conn.close()
        return {"id": order_id, "status": status}


def distance_miles(lat1, lng1, lat2, lng2):
    R = 3958.8
    d_lat = math.radians(lat2 - lat1)
    d_lng = math.radians(lng2 - lng1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lng / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


@app.get("/restaurants")
def get_restaurants(lat: float, lng: float):
    # restaurants = [
    #     {"name": "Sunrise Biscuit Co.", "lat": 33.76, "lng": -84.39, "offer": "Free hash browns over $8"},
    #     {"name": "Peach pit Burgers", "lat": 33.74, "lng": -84.36, "offer": "2-for-1 fries after 2PM"},
    #     {"name": "Sunrise Biscuit Co.", "lat": 33.77, "lng": -84.41, "offer": "10% off banh mi"}
    # ]
    # conn = sqlite3.connect(DB_PATH)
    with get_conn() as conn:
        # conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT id, name, lat, lng, offer FROM restaurants"
        ).fetchall()
        # conn.close()

    # restaurants = [dict(row) for row in rows]
    restaurants = rows

    for r in restaurants:
        r["dist"] = distance_miles(lat, lng, r["lat"], r["lng"])

    nearby = [r for r in restaurants if r["dist"] <= 2]
    nearby.sort(key=lambda r: r["dist"])
    return nearby

CREATE TABLE restaurants (
    id SERIAL PRIMARY KEY,
    name TEXT,
    lat DOUBLE PRECISION,
    lng DOUBLE PRECISION,
    offer TEXT
);

CREATE TABLE orders (
    id SERIAL PRIMARY KEY,
    restaurant_id INTEGER NOT NULL REFERENCES restaurants (id),
    customer_name TEXT NOT NULL,
    item TEXT NOT NULL,
    price_cents INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'placed' CHECK (
        status IN (
            'placed',
            'accepted',
            'preparing',
            'ready',
            'picked_up',
            'cancelled'
        )
    ),
    created_at TIMESTAMPTZ DEFAULT now()
);
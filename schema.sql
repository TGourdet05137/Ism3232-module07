-- J.Crew Factory: products, orders, promo codes, and exchange requests waiting for staff.

CREATE TABLE IF NOT EXISTS products (
    sku        TEXT PRIMARY KEY,
    name       TEXT NOT NULL,
    size       TEXT NOT NULL,
    price      REAL NOT NULL,
    stock      INTEGER NOT NULL,
    final_sale INTEGER NOT NULL  -- 1 means no exchanges, 0 means exchangeable
);

CREATE TABLE IF NOT EXISTS orders (
    order_id  TEXT PRIMARY KEY,
    customer  TEXT NOT NULL,
    sku       TEXT NOT NULL,
    status    TEXT NOT NULL,     -- processing, shipped, delivered, cancelled
    placed_on TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS promos (
    code        TEXT PRIMARY KEY,
    description TEXT NOT NULL,
    percent_off INTEGER NOT NULL,
    ends_on     TEXT NOT NULL,
    stackable   INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS change_requests (
    number    INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id  TEXT NOT NULL,
    new_value TEXT NOT NULL,
    status    TEXT NOT NULL DEFAULT 'waiting'
);

INSERT OR IGNORE INTO products (sku, name, size, price, stock, final_sale) VALUES
    ('SH-OX-S', 'oxford shirt', 'S', 39.50, 3, 0),
    ('SH-OX-M', 'oxford shirt', 'M', 39.50, 12, 0),
    ('SH-OX-L', 'oxford shirt', 'L', 39.50, 6, 0),
    ('BL-NV-S', 'navy blazer', 'S', 59.99, 2, 1),
    ('BL-NV-M', 'navy blazer', 'M', 59.99, 4, 1),
    ('SW-CR-M', 'crewneck sweater', 'M', 34.00, 0, 0),
    ('SW-CR-L', 'crewneck sweater', 'L', 34.00, 9, 0),
    ('CH-KH-M', 'khaki chinos', 'M', 29.99, 7, 0),
    ('CH-KH-L', 'khaki chinos', 'L', 29.99, 0, 0);

INSERT OR IGNORE INTO orders (order_id, customer, sku, status, placed_on) VALUES
    ('F100', 'Dana Cruz', 'SH-OX-M', 'delivered', '2026-11-10'),
    ('F101', 'Sam Okafor', 'CH-KH-M', 'shipped', '2026-11-24'),
    ('F102', 'Lee Park', 'SW-CR-M', 'delivered', '2026-11-12'),
    ('F103', 'Ana Silva', 'BL-NV-M', 'delivered', '2026-11-15'),
    ('F104', 'Max Duarte', 'SH-OX-L', 'processing', '2026-11-27'),
    ('F105', 'Ivy Chen', 'CH-KH-L', 'cancelled', '2026-11-20');

INSERT OR IGNORE INTO promos (code, description, percent_off, ends_on, stackable) VALUES
    ('FALL25', 'Fall markdown event', 25, '2026-12-01', 0),
    ('WELCOME10', 'New customer welcome offer', 10, '2027-03-31', 1),
    ('CYBER40', 'Cyber week doorbuster', 40, '2026-12-02', 0),
    ('SUMMER30', 'Summer clearance', 30, '2026-08-31', 0),
    ('EXTRA20', 'Extra savings on sale items', 20, '2026-12-31', 1);
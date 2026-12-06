# database.py
# Author: Tatyana Gourdet

import sqlite3
from pathlib import Path


def query_all(db_file, sql, values=()):
    """Run a SELECT and return every row as a dictionary."""
    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(sql, values).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def query_one(db_file, sql, values=()):
    """Run a SELECT and return the first row as a dictionary, or None."""
    rows = query_all(db_file, sql, values)
    if rows == []:
        return None
    return rows[0]


def change(db_file, sql, values=()):
    """Run an INSERT or UPDATE, save it, and return the ID of the last row inserted."""
    conn = sqlite3.connect(db_file)
    cursor = conn.execute(sql, values)
    conn.commit()
    row_id = cursor.lastrowid
    conn.close()
    return row_id


def create_tables(db_file):
    """Create the tables and the sample rows, unless they are already there."""
    with open(Path(__file__).with_name("schema.sql")) as f:
        script = f.read()
    conn = sqlite3.connect(db_file)
    conn.executescript(script)
    conn.commit()
    conn.close()


def find_order(db_file, order_id):
    """Return one order as a dictionary, or None if there is no such order."""
    return query_one(db_file, "SELECT * FROM orders WHERE order_id = ?", (order_id,))


def find_product(db_file, sku):
    """Return one product (one item in one size) as a dictionary, or None."""
    return query_one(db_file, "SELECT * FROM products WHERE sku = ?", (sku,))


def find_promo(db_file, code):
    """Return one promo code as a dictionary, or None."""
    return query_one(db_file, "SELECT * FROM promos WHERE code = ?", (code,))


def add_change_request(db_file, order_id, new_sku):
    """File a request for staff to review. Returns the request number.

    This only files the request. The checks (order delivered, not final sale,
    new size in stock) belong in tools.py before this is called.
    """
    return change(
        db_file,
        "INSERT INTO change_requests (order_id, new_value) VALUES (?, ?)",
        (order_id, new_sku),
    )


def find_request(db_file, number):
    """Return one change request as a dictionary, or None."""
    return query_one(
        db_file, "SELECT * FROM change_requests WHERE number = ?", (number,)
    )


def waiting_requests(db_file):
    """Return every request still waiting for staff, oldest first."""
    return query_all(
        db_file,
        "SELECT * FROM change_requests WHERE status = 'waiting' ORDER BY number",
    )


def approve_request(db_file, number):
    """Apply the exchange to the order, then mark the request approved.

    Returns a message saying what happened.
    """
    request = find_request(db_file, number)
    if request is None:
        return f"Request {number} not found."
    if request["status"] != "waiting":
        return f"Request {number} is already {request['status']}."
    change(
        db_file,
        "UPDATE orders SET sku = ? WHERE order_id = ?",
        (request["new_value"], request["order_id"]),
    )
    change(
        db_file,
        "UPDATE change_requests SET status = 'approved' WHERE number = ?",
        (number,),
    )
    return f"Request {number} approved."


def reject_request(db_file, number):
    """Mark a waiting request rejected without touching the order.

    Returns a message saying what happened.
    """
    request = find_request(db_file, number)
    if request is None:
        return f"Request {number} not found."
    if request["status"] != "waiting":
        return f"Request {number} is already {request['status']}."
    change(
        db_file,
        "UPDATE change_requests SET status = 'rejected' WHERE number = ?",
        (number,),
    )
    return f"Request {number} rejected."


def all_orders(db_file):
    """Return every order, for main.py to show."""
    return query_all(db_file, "SELECT * FROM orders ORDER BY order_id")


def orders_by_status(db_file):
    """Return how many orders have each status."""
    sql = (
        "SELECT status, COUNT(*) AS orders FROM orders GROUP BY status ORDER BY status"
    )
    return query_all(db_file, sql)


def set_product_stock(db_file, sku, stock):
    """Set how many of one product (one item in one size) are in stock."""
    change(db_file, "UPDATE products SET stock = ? WHERE sku = ?", (stock, sku))


def product_skus(db_file):
    """Return every product SKU, for the Staff tab's dropdown."""
    rows = query_all(db_file, "SELECT sku FROM products ORDER BY sku")
    return [row["sku"] for row in rows]


def reset_database(db_file):
    """Delete all four tables, then build them again from schema.sql."""
    conn = sqlite3.connect(db_file)
    conn.execute("DROP TABLE IF EXISTS change_requests")
    conn.execute("DROP TABLE IF EXISTS products")
    conn.execute("DROP TABLE IF EXISTS orders")
    conn.execute("DROP TABLE IF EXISTS promos")
    conn.commit()
    conn.close()
    create_tables(db_file)

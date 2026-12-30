import sqlite3
import os

DATABASE_PATH = os.path.join(
    os.path.dirname(__file__),
    "support.db"
)


def get_connection():
    conn = sqlite3.connect(DATABASE_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA busy_timeout = 15000")
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _ensure_column(cursor, table_name, column_name, column_def):
    cursor.execute(f"PRAGMA table_info({table_name})")
    existing_cols = [row["name"] for row in cursor.fetchall()]
    if column_name not in existing_cols:
        cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_def}")


def initialize_database():
    conn = get_connection()
    cursor = conn.cursor()

    # Customers Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            is_admin INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    _ensure_column(cursor, "customers", "is_admin", "INTEGER DEFAULT 0")

    # Conversations Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER,
            title TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        )
    """)

    # Messages Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER,
            sender TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id)
        )
    """)

    # Orders Table (for E-Commerce order status, returns & refunds)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_code TEXT UNIQUE NOT NULL,
            product_name TEXT NOT NULL,
            status TEXT NOT NULL,
            delivery_info TEXT NOT NULL,
            amount TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Support Tickets Table (for escalations & complaints)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER,
            conversation_id INTEGER,
            order_code TEXT,
            subject TEXT NOT NULL,
            description TEXT NOT NULL,
            status TEXT DEFAULT 'Open',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (customer_id) REFERENCES customers(id),
            FOREIGN KEY (conversation_id) REFERENCES conversations(id)
        )
    """)

    # Seed sample e-commerce orders if none exist
    sample_orders = [
        ("ORD1001", "Wireless Noise-Cancelling Headphones", "Shipped", "Expected delivery: Dec 02", "$129.00"),
        ("ORD1002", "Ergonomic Mechanical Keyboard", "Delivered", "Delivered on Nov 25", "$89.00"),
        ("ORD1003", "USB-C Fast Charging Dock", "Processing", "Packing at warehouse; ships in 24h", "$45.00"),
        ("ORD1004", "Noise-Cancelling Earbuds", "Out for Delivery", "Arriving today by 8:00 PM", "79.99"),
        ("ORD1005", "4K Webcam Pro", "Delivered", "Delivered on Nov 25 via BlueDart", "110.00"),
        ("ORD1006", "Ergonomic Laptop Stand", "Cancelled", "Cancelled by customer; refund processed", "34.50"),
    ]
    for order_code, product_name, status, delivery_info, amount in sample_orders:
        cursor.execute("""
            INSERT OR IGNORE INTO orders (order_code, product_name, status, delivery_info, amount)
            VALUES (?, ?, ?, ?, ?)
        """, (order_code, product_name, status, delivery_info, amount))

    conn.commit()
    conn.close()
    print("Database initialized successfully!")


if __name__ == "__main__":
    initialize_database()

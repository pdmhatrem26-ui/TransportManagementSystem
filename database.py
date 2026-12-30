
import sqlite3
import os
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "database", "tms.db")


def get_db_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    """)

    # Vehicles table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS vehicles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_number TEXT UNIQUE NOT NULL,
            vehicle_type TEXT NOT NULL,
            availability TEXT DEFAULT 'Available'
        )
    """)

    # Transport requests table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transport_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            pickup TEXT NOT NULL,
            destination TEXT NOT NULL,
            travel_date TEXT NOT NULL,
            description TEXT,
            driver_id INTEGER,
            vehicle_id INTEGER,
            status TEXT DEFAULT 'Pending',
            delivery_details TEXT,
            FOREIGN KEY (customer_id) REFERENCES users(id),
            FOREIGN KEY (driver_id) REFERENCES users(id),
            FOREIGN KEY (vehicle_id) REFERENCES vehicles(id)
        )
    """)

    # Insert demo users if they do not exist
    demo_users = [
        ("Customer One", "customer@tms.com", "customer123", "customer"),
        ("Transport Manager", "manager@tms.com", "manager123", "manager"),
        ("Administrator", "admin@tms.com", "admin123", "admin"),
        ("Driver One", "driver@tms.com", "driver123", "driver")
    ]

    for name, email, password, role in demo_users:
        cursor.execute(
            "SELECT id FROM users WHERE email = ?", (email,)
        )

        if cursor.fetchone() is None:
            cursor.execute("""
                INSERT INTO users (name, email, password, role)
                VALUES (?, ?, ?, ?)
            """, (
                name,
                email,
                generate_password_hash(password),
                role
            ))

    # Insert demo vehicles
    demo_vehicles = [
        ("MH01AB1234", "Truck"),
        ("MH02CD5678", "Van"),
        ("MH03EF9012", "Mini Truck")
    ]

    for number, vehicle_type in demo_vehicles:
        cursor.execute(
            "SELECT id FROM vehicles WHERE vehicle_number = ?",
            (number,)
        )

        if cursor.fetchone() is None:
            cursor.execute("""
                INSERT INTO vehicles (vehicle_number, vehicle_type)
                VALUES (?, ?)
            """, (number, vehicle_type))

    conn.commit()
    conn.close()

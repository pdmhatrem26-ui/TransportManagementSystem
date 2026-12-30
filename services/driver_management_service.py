
from database import get_db_connection
from werkzeug.security import generate_password_hash
import sqlite3
import re


# Validate email format
def is_valid_email(email):
    pattern = r"^[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}$"
    return re.match(pattern, email) is not None


# Get all registered drivers
def get_all_registered_drivers():

    conn = get_db_connection()

    try:
        drivers = conn.execute("""
            SELECT id, name, email
            FROM users
            WHERE role = 'driver'
            ORDER BY id DESC
        """).fetchall()

        return drivers

    finally:
        conn.close()


# Add a new driver
def add_driver(name, email, password):

    name = name.strip()
    email = email.strip().lower()

    if not name or not email or not password:
        return False, "All fields are required."

    if not is_valid_email(email):
        return False, "Please enter a valid email address."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    conn = get_db_connection()

    try:
        existing_driver = conn.execute("""
            SELECT id
            FROM users
            WHERE email = ?
        """, (email,)).fetchone()

        if existing_driver:
            return False, "Email address already exists."

        hashed_password = generate_password_hash(password)

        conn.execute("""
            INSERT INTO users (name, email, password, role)
            VALUES (?, ?, ?, 'driver')
        """, (name, email, hashed_password))

        conn.commit()

        return True, "Driver added successfully!"

    except sqlite3.IntegrityError:
        return False, "Could not add driver. Email may already exist."

    finally:
        conn.close()


# Get details of one driver
def get_driver_by_id(driver_id):

    conn = get_db_connection()

    try:
        driver = conn.execute("""
            SELECT id, name, email
            FROM users
            WHERE id = ? AND role = 'driver'
        """, (driver_id,)).fetchone()

        return driver

    finally:
        conn.close()


# Update driver details
def update_driver(driver_id, name, email, password=""):

    name = name.strip()
    email = email.strip().lower()
    password = password.strip()

    if not name or not email:
        return False, "Name and email are required."

    if not is_valid_email(email):
        return False, "Please enter a valid email address."

    if password and len(password) < 8:
        return False, "New password must contain at least 8 characters."

    conn = get_db_connection()

    try:
        driver = conn.execute("""
            SELECT id
            FROM users
            WHERE id = ? AND role = 'driver'
        """, (driver_id,)).fetchone()

        if not driver:
            return False, "Driver not found."

        existing_email = conn.execute("""
            SELECT id
            FROM users
            WHERE email = ? AND id != ?
        """, (email, driver_id)).fetchone()

        if existing_email:
            return False, "Email address already belongs to another user."

        if password:

            hashed_password = generate_password_hash(password)

            conn.execute("""
                UPDATE users
                SET name = ?, email = ?, password = ?
                WHERE id = ? AND role = 'driver'
            """, (name, email, hashed_password, driver_id))

        else:

            conn.execute("""
                UPDATE users
                SET name = ?, email = ?
                WHERE id = ? AND role = 'driver'
            """, (name, email, driver_id))

        conn.commit()

        return True, "Driver details updated successfully!"

    except sqlite3.IntegrityError:
        return False, "Could not update driver details."

    finally:
        conn.close()


from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash
from functools import wraps

from config import Config
from database import init_db, get_db_connection

app = Flask(__name__)
app.config.from_object(Config)

# Initialize database
init_db()


# Authentication decorator
def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login first.")
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return wrapper


# Authorization decorator
def role_required(*allowed_roles):
    def decorator(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            if "role" not in session:
                flash("Please login first.")
                return redirect(url_for("login"))

            if session["role"] not in allowed_roles:
                flash("Access denied!")
                return redirect(url_for("dashboard"))

            return function(*args, **kwargs)
        return wrapper
    return decorator


# Home page
@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))


# Login
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = get_db_connection()

        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        conn.close()

        if user and check_password_hash(user["password"], password):

            session.clear()
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]

            flash("Login successful!")
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.")

    return render_template("login.html")


# Dashboard
@app.route("/dashboard")
@login_required
def dashboard():

    return render_template(
        "dashboard.html",
        name=session["name"],
        role=session["role"]
    )


# Logout
@app.route("/logout")
@login_required
def logout():

    session.clear()
    flash("You have been logged out.")

    return redirect(url_for("login"))


# Create Transport Request
@app.route("/create-request", methods=["GET", "POST"])
@login_required
@role_required("customer")
def create_request():

    if request.method == "POST":

        pickup = request.form["pickup"].strip()
        destination = request.form["destination"].strip()
        travel_date = request.form["travel_date"]
        description = request.form["description"].strip()

        if not pickup or not destination or not travel_date:
            flash("Please fill in all required fields.")
            return redirect(url_for("create_request"))

        conn = get_db_connection()

        conn.execute("""
            INSERT INTO transport_requests
            (customer_id, pickup, destination, travel_date, description)
            VALUES (?, ?, ?, ?, ?)
        """, (
            session["user_id"],
            pickup,
            destination,
            travel_date,
            description
        ))

        conn.commit()
        conn.close()

        flash("Transport request created successfully!")

        return redirect(url_for("my_requests"))

    return render_template("create_request.html")


# View Customer Requests
@app.route("/my-requests")
@login_required
@role_required("customer")
def my_requests():

    conn = get_db_connection()

    requests_list = conn.execute("""
        SELECT *
        FROM transport_requests
        WHERE customer_id = ?
        ORDER BY id DESC
    """, (session["user_id"],)).fetchall()

    conn.close()

    return render_template(
        "my_requests.html",
        requests_list=requests_list
    )


# Assign Driver and Vehicle
@app.route("/assign-transport", methods=["GET", "POST"])
@login_required
@role_required("manager")
def assign_transport():

    conn = get_db_connection()

    if request.method == "POST":

        request_id = request.form["request_id"]
        driver_id = request.form["driver_id"]
        vehicle_id = request.form["vehicle_id"]

        # Check whether the request exists
        transport = conn.execute("""
            SELECT * FROM transport_requests
            WHERE id = ?
        """, (request_id,)).fetchone()

        # Check whether the selected user is a driver
        driver = conn.execute("""
            SELECT * FROM users
            WHERE id = ? AND role = 'driver'
        """, (driver_id,)).fetchone()

        # Check whether the vehicle is available
        vehicle = conn.execute("""
            SELECT * FROM vehicles
            WHERE id = ? AND availability = 'Available'
        """, (vehicle_id,)).fetchone()

        if not transport or transport["status"] != "Pending":
            flash("Invalid or already assigned transport request.")

        elif not driver:
            flash("Please select a valid driver.")

        elif not vehicle:
            flash("Selected vehicle is not available.")

        else:
            conn.execute("""
                UPDATE transport_requests
                SET driver_id = ?,
                    vehicle_id = ?,
                    status = 'Assigned'
                WHERE id = ?
            """, (driver_id, vehicle_id, request_id))

            conn.execute("""
                UPDATE vehicles
                SET availability = 'Assigned'
                WHERE id = ?
            """, (vehicle_id,))

            conn.commit()
            flash("Driver and vehicle assigned successfully!")

        conn.close()
        return redirect(url_for("assign_transport"))

    # Get all transport requests
    requests_list = conn.execute("""
        SELECT tr.*, u.name AS customer_name
        FROM transport_requests tr
        JOIN users u ON tr.customer_id = u.id
        ORDER BY tr.id DESC
    """).fetchall()

    # Get available drivers
    drivers = conn.execute("""
        SELECT id, name
        FROM users
        WHERE role = 'driver'
        ORDER BY name
    """).fetchall()

    # Get available vehicles
    vehicles = conn.execute("""
        SELECT id, vehicle_number, vehicle_type
        FROM vehicles
        WHERE availability = 'Available'
        ORDER BY vehicle_number
    """).fetchall()

    conn.close()

    return render_template(
        "assign_transport.html",
        requests_list=requests_list,
        drivers=drivers,
        vehicles=vehicles
    )


# Track Trip Status
@app.route("/track-trips")
@login_required
@role_required("customer")
def track_trips():

    conn = get_db_connection()

    trips = conn.execute("""
        SELECT
            tr.id,
            tr.pickup,
            tr.destination,
            tr.travel_date,
            tr.description,
            tr.status,
            u.name AS driver_name,
            v.vehicle_number,
            v.vehicle_type

        FROM transport_requests tr

        LEFT JOIN users u
        ON tr.driver_id = u.id

        LEFT JOIN vehicles v
        ON tr.vehicle_id = v.id

        WHERE tr.customer_id = ?

        ORDER BY tr.id DESC
    """, (session["user_id"],)).fetchall()

    conn.close()

    return render_template(
        "track_trips.html",
        trips=trips
    )

# Example role-protected routes
@app.route("/customer")
@login_required
@role_required("customer")
def customer_page():
    return "Customer access granted!"


@app.route("/manager")
@login_required
@role_required("manager")
def manager_page():
    return "Transport Manager access granted!"


@app.route("/admin")
@login_required
@role_required("admin")
def admin_page():
    return "Administrator access granted!"


@app.route("/driver")
@login_required
@role_required("driver")
def driver_page():
    return "Driver access granted!"


if __name__ == "__main__":
    app.run(debug=True)

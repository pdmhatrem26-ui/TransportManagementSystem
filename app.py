
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash
from functools import wraps

from config import Config
from database import init_db, get_db_connection

# Import Transport Request Service
from services.transport_service import (
    create_transport_request,
    get_customer_requests
)

# Import Assignment Service
from services.assignment_service import (
    assign_driver_vehicle,
    get_all_transport_requests,
    get_all_drivers,
    get_available_vehicles
)


app = Flask(__name__)
app.config.from_object(Config)

# Initialize database
init_db()


# ==========================================
# AUTHENTICATION
# ==========================================

def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            flash("Please login first.")
            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return wrapper


# ==========================================
# AUTHORIZATION
# ==========================================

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


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def home():

    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))


# ==========================================
# LOGIN
# ==========================================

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


# ==========================================
# DASHBOARD
# ==========================================

@app.route("/dashboard")
@login_required
def dashboard():

    return render_template(
        "dashboard.html",
        name=session["name"],
        role=session["role"]
    )


# ==========================================
# LOGOUT
# ==========================================

@app.route("/logout")
@login_required
def logout():

    session.clear()
    flash("You have been logged out.")

    return redirect(url_for("login"))


# ==========================================
# UC-04: CREATE TRANSPORT REQUEST
# ==========================================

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

        create_transport_request(
            session["user_id"],
            pickup,
            destination,
            travel_date,
            description
        )

        flash("Transport request created successfully!")

        return redirect(url_for("my_requests"))

    return render_template("create_request.html")


# ==========================================
# VIEW CUSTOMER REQUESTS
# ==========================================

@app.route("/my-requests")
@login_required
@role_required("customer")
def my_requests():

    requests_list = get_customer_requests(session["user_id"])

    return render_template(
        "my_requests.html",
        requests_list=requests_list
    )


# ==========================================
# UC-05: ASSIGN DRIVER AND VEHICLE
# ==========================================

@app.route("/assign-transport", methods=["GET", "POST"])
@login_required
@role_required("manager")
def assign_transport():

    if request.method == "POST":

        request_id = request.form["request_id"]
        driver_id = request.form["driver_id"]
        vehicle_id = request.form["vehicle_id"]

        # Call assignment service
        success, message = assign_driver_vehicle(
            request_id,
            driver_id,
            vehicle_id
        )

        flash(message)

        return redirect(url_for("assign_transport"))

    # Retrieve information through service functions
    requests_list = get_all_transport_requests()
    drivers = get_all_drivers()
    vehicles = get_available_vehicles()

    return render_template(
        "assign_transport.html",
        requests_list=requests_list,
        drivers=drivers,
        vehicles=vehicles
    )


# ==========================================
# UC-06: TRACK TRIP STATUS
# ==========================================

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


# ==========================================
# ROLE-BASED ACCESS TEST ROUTES
# ==========================================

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


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":
    app.run(debug=True)

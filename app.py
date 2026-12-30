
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
from services.tracking_service import get_customer_trips

from services.driver_service import (
    get_driver_trips,
    update_trip_status
)

from services.driver_management_service import (
    get_all_registered_drivers,
    add_driver,
    get_driver_by_id,
    update_driver
)


from flask_wtf.csrf import CSRFProtect

app = Flask(__name__)
app.config.from_object(Config)

# Enable CSRF protection
csrf = CSRFProtect(app)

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

@app.route("/logout", methods=["POST"])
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

    # Retrieve trip information using tracking service
    trips = get_customer_trips(session["user_id"])

    return render_template(
        "track_trips.html",
        trips=trips
    )


# UC-07: DRIVER TRIPS
@app.route("/driver-trips")
@login_required
@role_required("driver")
def driver_trips():

    trips = get_driver_trips(session["user_id"])

    return render_template(
        "driver_trips.html",
        trips=trips
    )


# UC-07: UPDATE TRIP / RECORD DELIVERY
@app.route("/update-trip/<int:trip_id>", methods=["GET", "POST"])
@login_required
@role_required("driver")
def update_trip(trip_id):

    # Get trips belonging to the logged-in driver
    trips = get_driver_trips(session["user_id"])

    # Find the requested trip
    trip = next(
        (item for item in trips if item["id"] == trip_id),
        None
    )

    if not trip:
        flash("Trip not found or access denied.")
        return redirect(url_for("driver_trips"))

    if request.method == "POST":

        new_status = request.form.get("status", "").strip()
        delivery_details = request.form.get(
            "delivery_details", ""
        ).strip()

        success, message = update_trip_status(
            session["user_id"],
            trip_id,
            new_status,
            delivery_details
        )

        if success:
            flash(message)
            return redirect(url_for("driver_trips"))

        flash(message)

    return render_template(
        "update_trip.html",
        trip=trip
    )



# UC-03: MANAGE DRIVERS
@app.route("/manage-drivers")
@login_required
@role_required("admin")
def manage_drivers():

    drivers = get_all_registered_drivers()

    return render_template(
        "manage_drivers.html",
        drivers=drivers
    )


# UC-03: ADD DRIVER
@app.route("/add-driver", methods=["GET", "POST"])
@login_required
@role_required("admin")
def add_new_driver():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        success, message = add_driver(
            name,
            email,
            password
        )

        flash(message)

        if success:
            return redirect(url_for("manage_drivers"))

    return render_template("add_driver.html")


# UC-03: EDIT DRIVER
@app.route("/edit-driver/<int:driver_id>", methods=["GET", "POST"])
@login_required
@role_required("admin")
def edit_driver(driver_id):

    driver = get_driver_by_id(driver_id)

    if not driver:
        flash("Driver not found.")
        return redirect(url_for("manage_drivers"))

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        success, message = update_driver(
            driver_id,
            name,
            email,
            password
        )

        flash(message)

        if success:
            return redirect(url_for("manage_drivers"))

    return render_template(
        "edit_driver.html",
        driver=driver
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

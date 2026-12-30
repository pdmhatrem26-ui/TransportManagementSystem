
from database import get_db_connection


# Assign driver and vehicle to a transport request
def assign_driver_vehicle(request_id, driver_id, vehicle_id):

    conn = get_db_connection()

    # Check whether the transport request exists
    transport = conn.execute("""
        SELECT *
        FROM transport_requests
        WHERE id = ?
    """, (request_id,)).fetchone()

    # Check whether the selected user is a driver
    driver = conn.execute("""
        SELECT *
        FROM users
        WHERE id = ? AND role = 'driver'
    """, (driver_id,)).fetchone()

    # Check whether the vehicle is available
    vehicle = conn.execute("""
        SELECT *
        FROM vehicles
        WHERE id = ? AND availability = 'Available'
    """, (vehicle_id,)).fetchone()

    if not transport or transport["status"] != "Pending":
        conn.close()
        return False, "Invalid or already assigned transport request."

    elif not driver:
        conn.close()
        return False, "Please select a valid driver."

    elif not vehicle:
        conn.close()
        return False, "Selected vehicle is not available."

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
        conn.close()

        return True, "Driver and vehicle assigned successfully!"


# Get all transport requests
def get_all_transport_requests():

    conn = get_db_connection()

    requests_list = conn.execute("""
        SELECT tr.*, u.name AS customer_name
        FROM transport_requests tr
        JOIN users u ON tr.customer_id = u.id
        ORDER BY tr.id DESC
    """).fetchall()

    conn.close()

    return requests_list


# Get all drivers
def get_all_drivers():

    conn = get_db_connection()

    drivers = conn.execute("""
        SELECT id, name
        FROM users
        WHERE role = 'driver'
        ORDER BY name
    """).fetchall()

    conn.close()

    return drivers


# Get all available vehicles
def get_available_vehicles():

    conn = get_db_connection()

    vehicles = conn.execute("""
        SELECT id, vehicle_number, vehicle_type
        FROM vehicles
        WHERE availability = 'Available'
        ORDER BY vehicle_number
    """).fetchall()

    conn.close()

    return vehicles


from database import get_db_connection


# Get all trips assigned to a particular driver
def get_driver_trips(driver_id):

    conn = get_db_connection()

    trips = conn.execute("""
        SELECT
            tr.id,
            tr.pickup,
            tr.destination,
            tr.travel_date,
            tr.description,
            tr.status,
            tr.delivery_details,
            u.name AS customer_name,
            v.vehicle_number,
            v.vehicle_type
        FROM transport_requests tr
        JOIN users u ON tr.customer_id = u.id
        LEFT JOIN vehicles v ON tr.vehicle_id = v.id
        WHERE tr.driver_id = ?
        ORDER BY tr.id DESC
    """, (driver_id,)).fetchall()

    conn.close()

    return trips


# Update trip status and delivery details
def update_trip_status(driver_id, trip_id, new_status, delivery_details=""):

    conn = get_db_connection()

    trip = conn.execute("""
        SELECT id, status
        FROM transport_requests
        WHERE id = ? AND driver_id = ?
    """, (trip_id, driver_id)).fetchone()

    if not trip:
        conn.close()
        return False, "Trip not found or you are not authorized."

    current_status = trip["status"]

    # Validate status transitions
    if current_status == "Assigned" and new_status == "In Transit":
        pass

    elif current_status == "In Transit" and new_status == "Delivered":
        if not delivery_details.strip():
            conn.close()
            return False, "Please enter delivery details."

    else:
        conn.close()
        return False, "Invalid trip status update."

    conn.execute("""
        UPDATE transport_requests
        SET status = ?,
            delivery_details = ?
        WHERE id = ? AND driver_id = ?
    """, (
        new_status,
        delivery_details.strip(),
        trip_id,
        driver_id
    ))

    conn.commit()
    conn.close()

    return True, "Trip status updated successfully!"

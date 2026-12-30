
from database import get_db_connection


# Get all trips belonging to a customer
def get_customer_trips(customer_id):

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
    """, (customer_id,)).fetchall()

    conn.close()

    return trips

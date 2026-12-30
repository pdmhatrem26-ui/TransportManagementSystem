
from database import get_db_connection


def create_transport_request(customer_id, pickup, destination,
                             travel_date, description):

    conn = get_db_connection()

    conn.execute("""
        INSERT INTO transport_requests
        (customer_id, pickup, destination, travel_date, description)
        VALUES (?, ?, ?, ?, ?)
    """, (
        customer_id,
        pickup,
        destination,
        travel_date,
        description
    ))

    conn.commit()
    conn.close()


def get_customer_requests(customer_id):

    conn = get_db_connection()

    requests_list = conn.execute("""
        SELECT *
        FROM transport_requests
        WHERE customer_id = ?
        ORDER BY id DESC
    """, (customer_id,)).fetchall()

    conn.close()

    return requests_list

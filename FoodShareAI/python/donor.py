from database import get_connection

def register_donor(name, email, password, address, contact):
    """Registers a new food donor in SQLite database."""
    if not name or not email or not password or not address or not contact:
        return {"success": False, "message": "All fields are required."}
    
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO donors (name, email, password, address, contact) VALUES (?, ?, ?, ?, ?)",
            (name, email, password, address, contact)
        )
        conn.commit()
        return {"success": True, "message": "Donor registered successfully."}
    except Exception as e:
        if "UNIQUE" in str(e):
            return {"success": False, "message": "Email address already registered."}
        return {"success": False, "message": f"Error: {str(e)}"}
    finally:
        conn.close()

def login_donor(email, password):
    """Logs in a donor and returns their details if credentials match."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, email, address, contact FROM donors WHERE email = ? AND password = ?", (email, password))
    row = cursor.fetchone()
    conn.close()
    if row:
        return {
            "success": True, 
            "user": {
                "id": row["id"],
                "name": row["name"],
                "email": row["email"],
                "address": row["address"],
                "contact": row["contact"],
                "role": "donor"
            }
        }
    return {"success": False, "message": "Invalid email or password."}

def create_donation(donor_id, food_name, category, quantity, expiry_time, pickup_location, contact_number):
    """Saves a new food donation record in the SQlite system."""
    if not food_name or not category or not quantity or not expiry_time or not pickup_location or not contact_number:
        return {"success": False, "message": "All food details are required."}
    
    try:
        qty_val = float(quantity)
        if qty_val <= 0:
            return {"success": False, "message": "Quantity must be greater than zero."}
    except ValueError:
        return {"success": False, "message": "Quantity must be a valid number."}

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO donations (donor_id, food_name, category, quantity, expiry_time, pickup_location, contact_number, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'Available')
        """, (donor_id, food_name, category, qty_val, expiry_time, pickup_location, contact_number))
        conn.commit()
        return {"success": True, "message": "Food donation listed successfully!"}
    except Exception as e:
        return {"success": False, "message": f"Failed to list donation: {str(e)}"}
    finally:
        conn.close()

def get_donor_donations(donor_id):
    """Retrieves all donations created by a specific donor."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT d.*, 
        (SELECT COUNT(*) FROM requests r WHERE r.donation_id = d.id) as request_count
        FROM donations d 
        WHERE d.donor_id = ? 
        ORDER BY d.id DESC
    """, (donor_id,))
    rows = cursor.fetchall()
    conn.close()
    
    result = []
    for r in rows:
        result.append({
            "id": r["id"],
            "food_name": r["food_name"],
            "category": r["category"],
            "quantity": r["quantity"],
            "expiry_time": r["expiry_time"],
            "pickup_location": r["pickup_location"],
            "contact_number": r["contact_number"],
            "status": r["status"],
            "created_at": r["created_at"],
            "request_count": r["request_count"]
        })
    return result

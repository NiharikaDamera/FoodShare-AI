from database import get_connection

def register_receiver(name, email, password, org_type, address, contact):
    """Registers a new food receiver or NGO."""
    if not name or not email or not password or not org_type or not address or not contact:
        return {"success": False, "message": "All fields are required."}
    
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO receivers (name, email, password, org_type, address, contact) VALUES (?, ?, ?, ?, ?, ?)",
            (name, email, password, org_type, address, contact)
        )
        conn.commit()
        return {"success": True, "message": "NGO/Receiver registered successfully."}
    except Exception as e:
        if "UNIQUE" in str(e):
            return {"success": False, "message": "Email address already registered."}
        return {"success": False, "message": f"Error: {str(e)}"}
    finally:
        conn.close()

def login_receiver(email, password):
    """Logs in a receiver/NGO and returns details."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, email, org_type, address, contact FROM receivers WHERE email = ? AND password = ?", (email, password))
    row = cursor.fetchone()
    conn.close()
    if row:
        return {
            "success": True, 
            "user": {
                "id": row["id"],
                "name": row["name"],
                "email": row["email"],
                "org_type": row["org_type"],
                "address": row["address"],
                "contact": row["contact"],
                "role": "receiver"
            }
        }
    return {"success": False, "message": "Invalid email or password."}

def get_available_food(search=None, category=None, quantity=None, location=None, availability=None):
    """Gets available food lists with optional filters."""
    conn = get_connection()
    cursor = conn.cursor()
    
    query = """
        SELECT d.*, dn.name as donor_name 
        FROM donations d
        JOIN donors dn ON d.donor_id = dn.id
        WHERE 1=1
    """
    params = []
    
    if search:
        query += " AND (d.food_name LIKE ? OR dn.name LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])
    
    if category and category != "All":
        query += " AND d.category = ?"
        params.append(category)
        
    if quantity:
        try:
            qty_val = float(quantity)
            query += " AND d.quantity >= ?"
            params.append(qty_val)
        except ValueError:
            pass
            
    if location:
        query += " AND (d.pickup_location LIKE ? OR dn.address LIKE ?)"
        params.extend([f"%{location}%", f"%{location}%"])
        
    if availability:
        if availability == "Available":
            query += " AND d.status = 'Available'"
        elif availability == "Requested":
            query += " AND d.status = 'Requested'"
        elif availability == "Collected":
            query += " AND d.status = 'Collected'"
        elif availability == "Expired":
            query += " AND d.status = 'Expired'"
    else:
        # By default list only active unclaimed items (Available and Requested, or Expired since AI prioritization can display them)
        query += " AND d.status IN ('Available', 'Requested')"
        
    query += " ORDER BY d.id DESC"
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    
    results = []
    for r in rows:
        results.append({
            "id": r["id"],
            "donor_id": r["donor_id"],
            "donor_name": r["donor_name"],
            "food_name": r["food_name"],
            "category": r["category"],
            "quantity": r["quantity"],
            "expiry_time": r["expiry_time"],
            "pickup_location": r["pickup_location"],
            "contact_number": r["contact_number"],
            "status": r["status"],
            "created_at": r["created_at"]
        })
    return results

def request_food(donation_id, receiver_id):
    """Creates a new food request and puts the donation in a Requested status."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        # Check if the food is still Available
        cursor.execute("SELECT status, food_name FROM donations WHERE id = ?", (donation_id,))
        donation = cursor.fetchone()
        if not donation:
            return {"success": False, "message": "Donation does not exist."}
        
        if donation["status"] != "Available":
            return {"success": False, "message": f"Sorry, '{donation['food_name']}' is already {donation['status'].lower()}."}
        
        # Check if this receiver already requested this
        cursor.execute("SELECT id FROM requests WHERE donation_id = ? AND receiver_id = ?", (donation_id, receiver_id))
        if cursor.fetchone():
            return {"success": False, "message": "You have already requested this donation."}

        # Insert new request
        cursor.execute("""
            INSERT INTO requests (donation_id, receiver_id, status)
            VALUES (?, ?, 'Pending')
        """, (donation_id, receiver_id))
        
        # Update donation status to Requested
        cursor.execute("UPDATE donations SET status = 'Requested' WHERE id = ?", (donation_id,))
        
        conn.commit()
        return {"success": True, "message": "Food request submitted successfully. Please wait for collection approval."}
    except Exception as e:
        return {"success": False, "message": f"Failed to execute request: {str(e)}"}
    finally:
        conn.close()

def get_receiver_requests(receiver_id):
    """Fetches all food requests made by a specific receiver."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT r.id as request_id, r.status as request_status, r.requested_at,
               d.id as donation_id, d.food_name, d.category, d.quantity, d.expiry_time, d.pickup_location, d.contact_number,
               dn.name as donor_name
        FROM requests r
        JOIN donations d ON r.donation_id = d.id
        JOIN donors dn ON d.donor_id = dn.id
        WHERE r.receiver_id = ?
        ORDER BY r.id DESC
    """, (receiver_id,))
    rows = cursor.fetchall()
    conn.close()
    
    results = []
    for r in rows:
        results.append({
            "request_id": r["request_id"],
            "request_status": r["request_status"],
            "requested_at": r["requested_at"],
            "donation_id": r["donation_id"],
            "food_name": r["food_name"],
            "category": r["category"],
            "quantity": r["quantity"],
            "expiry_time": r["expiry_time"],
            "pickup_location": r["pickup_location"],
            "contact_number": r["contact_number"],
            "donor_name": r["donor_name"]
        })
    return results

def mark_collected(request_id, remarks=""):
    """Marks a requested food item as safely collected by the receiver/NGO."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT donation_id, receiver_id, status FROM requests WHERE id = ?", (request_id,))
        req = cursor.fetchone()
        if not req:
            return {"success": False, "message": "Request record not found."}
        
        donation_id = req["donation_id"]
        receiver_id = req["receiver_id"]
        
        # Check current status of donation
        cursor.execute("SELECT status FROM donations WHERE id = ?", (donation_id,))
        don = cursor.fetchone()
        if not don:
            return {"success": False, "message": "Donation record not found."}
            
        if don["status"] == "Collected":
            return {"success": False, "message": "This donation is already marked as collected."}

        # Update requests status
        cursor.execute("UPDATE requests SET status = 'Collected' WHERE id = ?", (request_id,))
        # Update donation status
        cursor.execute("UPDATE donations SET status = 'Collected' WHERE id = ?", (donation_id,))
        # Insert collection history
        cursor.execute("""
            INSERT INTO collection_history (request_id, donation_id, receiver_id, remarks)
            VALUES (?, ?, ?, ?)
        """, (request_id, donation_id, receiver_id, remarks or "Food collected carefully from donor."))
        
        conn.commit()
        return {"success": True, "message": "Donation marked as collected! Thank you for reducing food waste."}
    except Exception as e:
        return {"success": False, "message": f"Error marking collection: {str(e)}"}
    finally:
        conn.close()

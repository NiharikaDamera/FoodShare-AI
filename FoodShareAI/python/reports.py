from database import get_connection
from datetime import datetime

def get_platform_statistics():
    """Calculates general dashboard stats, waste reduction factors, and success rates."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. Total donations count
    cursor.execute("SELECT COUNT(*) FROM donations")
    total_donations = cursor.fetchone()[0]

    # 2. Available donations
    cursor.execute("SELECT COUNT(*) FROM donations WHERE status = 'Available'")
    available_donations = cursor.fetchone()[0]

    # 3. Collected donations
    cursor.execute("SELECT COUNT(*) FROM donations WHERE status = 'Collected'")
    collected_donations = cursor.fetchone()[0]

    # 4. Expired donations
    cursor.execute("SELECT COUNT(*) FROM donations WHERE status = 'Expired'")
    expired_donations = cursor.fetchone()[0]

    # 5. Success rate = (Collected / Total) * 100
    success_rate = 0.0
    if total_donations > 0:
        success_rate = (collected_donations / total_donations) * 100.0

    # 6. Total waste saved in kilograms (from collected donations)
    cursor.execute("SELECT SUM(quantity) FROM donations WHERE status = 'Collected'")
    waste_saved = cursor.fetchone()[0] or 0.0

    # 7. Number of meals provided (Assume 1 kg of food provides roughly 2.5 meals)
    meals_provided = int(waste_saved * 2.5)

    conn.close()
    
    return {
        "total_donations": total_donations,
        "available_donations": available_donations,
        "collected_donations": collected_donations,
        "expired_donations": expired_donations,
        "success_rate": round(success_rate, 1),
        "total_waste_saved_kg": round(waste_saved, 1),
        "meals_provided": meals_provided
    }

def generate_daily_donation_report():
    """Generates a list of all donations created today."""
    conn = get_connection()
    cursor = conn.cursor()
    
    today_str = datetime.now().strftime("%Y-%m-%d")
    
    cursor.execute("""
        SELECT d.*, dn.name as donor_name 
        FROM donations d
        JOIN donors dn ON d.donor_id = dn.id
        WHERE d.created_at LIKE ? OR date(d.created_at) = date('now')
        ORDER BY d.id DESC
    """, (f"%{today_str}%",))
    
    rows = cursor.fetchall()
    conn.close()
    
    results = []
    for r in rows:
        results.append({
            "id": r["id"],
            "food_name": r["food_name"],
            "donor_name": r["donor_name"],
            "category": r["category"],
            "quantity": r["quantity"],
            "expiry_time": r["expiry_time"],
            "status": r["status"],
            "created_at": r["created_at"]
        })
    return results

def generate_collection_report():
    """Generates a clean report of all successful food collections with receiver context."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT ch.collected_at, ch.remarks,
               d.food_name, d.category, d.quantity,
               dn.name as donor_name,
               rc.name as receiver_name, rc.org_type
        FROM collection_history ch
        JOIN donations d ON ch.donation_id = d.id
        JOIN donors dn ON d.donor_id = dn.id
        JOIN receivers rc ON ch.receiver_id = rc.id
        ORDER BY ch.id DESC
    """)
    
    rows = cursor.fetchall()
    conn.close()
    
    results = []
    for r in rows:
        results.append({
            "collected_at": r["collected_at"],
            "remarks": r["remarks"],
            "food_name": r["food_name"],
            "category": r["category"],
            "quantity": r["quantity"],
            "donor_name": r["donor_name"],
            "receiver_name": r["receiver_name"],
            "org_type": r["org_type"]
        })
    return results

def generate_expired_report():
    """Generates a report of all items that went to waste (Expired status)."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT d.*, dn.name as donor_name, dn.contact as donor_contact
        FROM donations d
        JOIN donors dn ON d.donor_id = dn.id
        WHERE d.status = 'Expired'
        ORDER BY d.id DESC
    """)
    
    rows = cursor.fetchall()
    conn.close()
    
    results = []
    for r in rows:
        results.append({
            "id": r["id"],
            "food_name": r["food_name"],
            "donor_name": r["donor_name"],
            "category": r["category"],
            "quantity": r["quantity"],
            "expiry_time": r["expiry_time"],
            "donor_contact": r["donor_contact"]
        })
    return results

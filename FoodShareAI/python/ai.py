from datetime import datetime
from database import get_connection

def calculate_priority_score(donation, receiver_location=None):
    """
    Calculates a custom priority score for a donation based on:
    1. Remaining expiry time (Expiry Weight - max 50 points)
    2. Food quantity (Quantity Weight - max 15 points)
    3. Category demand (Demand Weight - max 15 points)
    4. Distance/Location matching (Distance Weight - max 20 points)
    
    Total Score is out of 100 points.
    """
    expiry_weight = 0
    quantity_weight = 0
    demand_weight = 0
    distance_weight = 0
    
    # 1. Remaining Expiry Time calculation
    try:
        expiry_dt = datetime.strptime(donation["expiry_time"], "%Y-%m-%d %H:%M")
        now = datetime.now()
        time_rem = expiry_dt - now
        hours_rem = time_rem.total_seconds() / 3600.0
    except Exception:
        hours_rem = 0.0

    if hours_rem <= 0:
        # Expired food should have a priority score of 0 so it's filtered
        return 0, {"expiry": 0, "quantity": 0, "demand": 0, "distance": 0, "hours_left": hours_rem}
    
    # Prioritize items closer to expiring, but with enough time to rescue
    if hours_rem <= 3:
        expiry_weight = 50   # Extremely urgent! Less than 3 hours left
    elif hours_rem <= 8:
        expiry_weight = 40   # Highly urgent! 3 to 8 hours left
    elif hours_rem <= 18:
        expiry_weight = 25   # Mild urgency. 8 to 18 hours left
    else:
        expiry_weight = 10   # Standard urgency. More than 18 hours
        
    # 2. Quantity Weight (Bigger quantities mean more meals saved, thus higher collective impact)
    qty = float(donation.get("quantity", 0))
    if qty >= 20.0:
        quantity_weight = 15 # Feeds lots of people
    elif qty >= 10.0:
        quantity_weight = 10 # Feeds moderate crowd
    elif qty >= 5.0:
        quantity_weight = 5  # Medium quantity
    else:
        quantity_weight = 2  # Small batch

    # 3. Demand Weight (Veg food has high universal appeal, non-veg is also highly requested but has smaller target demographic)
    category = donation.get("category", "Veg")
    if category == "Veg":
        demand_weight = 15
    else:
        demand_weight = 10  # Non-veg demands strict refrigeration, smaller target base

    # 4. Distance / Location Match (Simple substring proximity search between receiver and pickup points)
    if receiver_location:
        pickup_loc = donation.get("pickup_location", "").lower()
        rec_loc = receiver_location.lower()
        # Clean them to avoid trivial mismatches
        if rec_loc in pickup_loc or pickup_loc in rec_loc:
            distance_weight = 20  # Same neighborhood / building
        elif any(part in pickup_loc for part in rec_loc.replace(",", " ").split() if len(part) > 3):
            distance_weight = 15  # Partial address match (same street or district)
        else:
            distance_weight = 5   # Different area but same city range
    else:
        # Default distance factor if receiver location isn't provided
        distance_weight = 10

    total_score = expiry_weight + quantity_weight + demand_weight + distance_weight
    breakdown = {
        "expiry": expiry_weight,
        "quantity": quantity_weight,
        "demand": demand_weight,
        "distance": distance_weight,
        "hours_left": max(0, round(hours_rem, 1))
    }
    
    return total_score, breakdown

def get_prioritized_recommendations(receiver_id=None):
    """
    Gets active available food donations sorted by calculated AI Priority Score.
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. Fetch receiver's city/address for distance weight if receiver_id is provided
    receiver_address = None
    if receiver_id:
        cursor.execute("SELECT address FROM receivers WHERE id = ?", (receiver_id,))
        row = cursor.fetchone()
        if row:
            receiver_address = row["address"]
            
    # 2. Get active available donations
    cursor.execute("""
        SELECT d.*, dn.name as donor_name, dn.address as donor_address 
        FROM donations d
        JOIN donors dn ON d.donor_id = dn.id
        WHERE d.status = 'Available'
    """)
    donations = cursor.fetchall()
    conn.close()
    
    recommendations = []
    for d in donations:
        donation_dict = dict(d)
        score, breakdown = calculate_priority_score(donation_dict, receiver_address)
        
        # Only suggest food that isn't expired
        if score > 0:
            donation_dict["priority_score"] = score
            donation_dict["breakdown"] = breakdown
            recommendations.append(donation_dict)
            
    # Sort from highest priority to lowest priority
    recommendations.sort(key=lambda x: x["priority_score"], reverse=True)
    return recommendations

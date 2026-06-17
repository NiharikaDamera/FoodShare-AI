import sqlite3
import os
from datetime import datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "database.db")

def get_connection():
    """Returns a connection to the SQLite database with row factory enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Creates the SQLite tables if they do not exist."""
    conn = get_connection()
    cursor = conn.cursor()

    # 1. Donors Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS donors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        address TEXT NOT NULL,
        contact TEXT NOT NULL
    )
    """)

    # 2. Receivers Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS receivers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        org_type TEXT NOT NULL, -- NGO, Individual, Shelter, Orphanage
        address TEXT NOT NULL,
        contact TEXT NOT NULL
    )
    """)

    # 3. Food Donations Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS donations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        donor_id INTEGER,
        food_name TEXT NOT NULL,
        category TEXT NOT NULL, -- Veg / Non-Veg
        quantity REAL NOT NULL, -- in kg or number of meals
        expiry_time TEXT NOT NULL, -- Datetime string YYYY-MM-DD HH:MM
        pickup_location TEXT NOT NULL,
        contact_number TEXT NOT NULL,
        status TEXT DEFAULT 'Available', -- 'Available', 'Requested', 'Collected', 'Expired'
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (donor_id) REFERENCES donors (id) ON DELETE CASCADE
    )
    """)

    # 4. Food Requests Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        donation_id INTEGER,
        receiver_id INTEGER,
        status TEXT DEFAULT 'Pending', -- 'Pending', 'Approved', 'Rejected', 'Collected'
        requested_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (donation_id) REFERENCES donations (id) ON DELETE CASCADE,
        FOREIGN KEY (receiver_id) REFERENCES receivers (id) ON DELETE CASCADE
    )
    """)

    # 5. Collection History Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS collection_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        request_id INTEGER,
        donation_id INTEGER,
        receiver_id INTEGER,
        collected_at TEXT DEFAULT CURRENT_TIMESTAMP,
        remarks TEXT,
        FOREIGN KEY (request_id) REFERENCES requests (id) ON DELETE SET NULL,
        FOREIGN KEY (donation_id) REFERENCES donations (id) ON DELETE CASCADE,
        FOREIGN KEY (receiver_id) REFERENCES receivers (id) ON DELETE CASCADE
    )
    """)

    conn.commit()
    conn.close()
    print("Database initialized successfully.")

def seed_db():
    """Seeds the database with realistic sample data for demo and reporting."""
    conn = get_connection()
    cursor = conn.cursor()

    # Check if we already have users
    cursor.execute("SELECT COUNT(*) FROM donors")
    if cursor.fetchone()[0] > 0:
        conn.close()
        return

    # Seed Donors
    donors = [
        ("The Grand Palace Hotel", "grandpalace@example.com", "pass123", "Downtown Main St, Suite 400", "+1 555-0192"),
        ("Green & Fresh Bakery", "freshbakery@example.com", "pass123", "East Side Lanes, BLDG 12", "+1 555-0143"),
        ("Sunshine College Hostel", "sunshinehostel@example.com", "pass123", "University Campus Quad B", "+1 555-4981"),
        ("Sarah's Bakery", "sarah@example.com", "pass123", "West Market Plaza, Shop 5", "+1 555-2311")
    ]
    cursor.executemany("INSERT INTO donors (name, email, password, address, contact) VALUES (?, ?, ?, ?, ?)", donors)

    # Seed Receivers
    receivers = [
        ("Hope Food Rescue NGO", "hope@example.com", "pass123", "NGO", "32 Shelter Way, Uptown", "+1 555-7722"),
        ("Grace Community Kitchen", "grace@example.com", "pass123", "Shelter", "88 Unity Boulevard", "+1 555-9011"),
        ("Little Flowers Orphanage", "flowers@example.com", "pass123", "Orphanage", "14 Care Lane, Northside", "+1 555-4554")
    ]
    cursor.executemany("INSERT INTO receivers (name, email, password, org_type, address, contact) VALUES (?, ?, ?, ?, ?, ?)", receivers)

    conn.commit()

    # Current time refs
    now = datetime.now()
    
    # 1. Active available donations
    t1 = (now + timedelta(hours=4)).strftime("%Y-%m-%d %H:%M")
    t2 = (now + timedelta(hours=14)).strftime("%Y-%m-%d %H:%M")
    t3 = (now + timedelta(hours=2)).strftime("%Y-%m-%d %H:%M")
    
    # We add 1 already requested, some available, some already collected, and some expired.
    donations = [
        # Available
        (1, "Vegetable Fried Rice & Curry", "Veg", 15.0, t1, "Hotel Lobby pickup desk", "+1 555-0192", 'Available'),
        (2, "Assorted Sweet Pastries & Bread", "Veg", 8.0, t2, "Backdoor dispatch, ring bell", "+1 555-0143", 'Available'),
        (3, "Spicy Chicken Biryani", "Non-Veg", 25.0, t3, "Hostel Mess counter", "+1 555-4981", 'Available'),
        # Already Collected (History)
        (1, "Paneer Butter Masala & Roti", "Veg", 12.0, (now - timedelta(hours=5)).strftime("%Y-%m-%d %H:%M"), "Palace Loading Dock", "+1 555-0192", 'Collected'),
        (3, "Egg Fried Rice", "Non-Veg", 10.0, (now - timedelta(hours=8)).strftime("%Y-%m-%d %H:%M"), "Hostel kitchen entrance", "+1 555-4981", 'Collected'),
        # Expired
        (4, "Mixed Vegetable Salad", "Veg", 5.0, (now - timedelta(hours=2)).strftime("%Y-%m-%d %H:%M"), "Salad Counter", "+1 555-2311", 'Expired'),
        # Requested
        (2, "Chocolate Croissants", "Veg", 6.0, (now + timedelta(hours=6)).strftime("%Y-%m-%d %H:%M"), "Pastry desk", "+1 555-0143", 'Requested')
    ]
    cursor.executemany("""
        INSERT INTO donations (donor_id, food_name, category, quantity, expiry_time, pickup_location, contact_number, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, donations)

    # Seed Requests & Collection History
    # Request for Collected Paneer Butter Masala (id=4)
    cursor.execute("INSERT INTO requests (donation_id, receiver_id, status) VALUES (4, 1, 'Collected')")
    cursor.execute("INSERT INTO collection_history (request_id, donation_id, receiver_id, remarks) VALUES (1, 4, 1, 'Safe collection. Food helped feed 24 people.')")

    # Request for Collected Egg Fried Rice (id=5)
    cursor.execute("INSERT INTO requests (donation_id, receiver_id, status) VALUES (5, 2, 'Collected')")
    cursor.execute("INSERT INTO collection_history (request_id, donation_id, receiver_id, remarks) VALUES (2, 5, 2, 'Excellent quality. Thank you to the donor.')")

    # Pending request for Chocolate Croissants (id=7)
    cursor.execute("INSERT INTO requests (donation_id, receiver_id, status) VALUES (7, 3, 'Pending')")

    conn.commit()
    conn.close()
    print("Database seeded with sample records.")

if __name__ == "__main__":
    init_db()
    seed_db()

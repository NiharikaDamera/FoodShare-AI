# FoodShare AI – Food Waste Exchange System
**An Academic Mini-Project showing Relational Database design, Business CRUD, and algorithmic AI prioritization built entirely with Python, SQLite, HTML, CSS, and vanilla JS.**

---

## 1. Project Abstract
Globally, nearly one-third of all food produced is lost or wasted, while millions suffer from food insecurity and malnutrition. **FoodShare AI** is a lightweight, responsive food exchange platform that solves this distribution bottleneck. By enabling hospitality establishments, households, and hostels (Donors) to instantly register and list prepared surplus food, the platform allows local relief homes, orphanages, and food relief associations (Receivers/NGOs) to claim and retrieve meals. Behind the scenes, a custom Rule-Based AI prioritization calculates an impact-factor safety score, ranking listings by imminent urgency. Built with modular, native standard libraries, this project avoids complex framework dependencies, representing a perfect blueprint for standard academic evaluations.

---

## 2. Problem Statement
The contemporary food supply chain fails to bridge the gap between commercial food surpluses and low-income food deficits. Hotels, events, bakeries, school cafeterias, and hostels routinely throw away massive batches of freshly prepared wholesome nutrition due to rigid overproduction margins. Meanwhile, local communities lack real-time conduits to discover and claim this inventory before it spoils. General classification boards do not sort listing feeds by urgent expiry limits or load factors, resulting in slow claim execution times and high rates of waste.

---

## 3. Operational Objectives
1. **Reduce Landfill Waste**: Intercept surplus preparation batches and safely reroute them, curbing greenhouse gases emitted by decomposing food bulk.
2. **Support Needy Groups**: Supply clean, warm meals to shelters, orphanages, and community programs instantly.
3. **Smart Priority Retrieval**: Develop an AI algorithm to prioritize listings automatically, placing highly urgent, large, and nearby foods at the very top of user lists.
4. **Platform Transparency**: Generate comprehensive analytical audit logs documenting Daily Postings, Expired assets, and saved volume metrics.

---

## 4. Key Features
- **Secure Accounts**: Custom registration and authentication managers for both food Donors and receiving NGOs.
- **Smart Priority Recommendation Feed (AI module)**: Calculates an urgency score out of 100 based on expiry hours remaining, quantity size, category appeal, and local district distances.
- **Interactive Directory Feed**: Complete filter consoles allowing NGOs to query food titles, vegetarian/non-vegetarian scopes, bulk weight, and regional city ranges.
- **Delivery Auditing**: Live collection tracking requiring receiver collection approvals and qualitative delivery feedback.
- **Formal Audit Reports**: Live generation of Daily Donation reports, collection/rescue reports, and wasted food logs.
- **Multi-Mode Console Access**: Includes a standalone Python terminal interface (`python/menu.py`) allowing command-line operations parallel to the Web interface.

---

## 5. System Requirements

### Software Requirements
- **Runtime Environment**: Python 3.8 or above
- **Database Engine**: Sqlite3 (built into core Python distributions)
- **Web Interface**: HTML5, custom Tailwind emerald CSS declarations, Vanilla JS
- **Integration Layer**: Standard Python HTTPServer (`http.server`) & Node.js Express launcher

### Hardware Requirements
- **Processor**: Dual-Core 1.8 GHz CPU or higher
- **RAM**: 2 GB Shared RAM
- **Storage Space**: 100 MB free space (database, CSS, python indices)

---

## 6. Database Table Schema
The database contains 5 normalized tables in SQLite (`database.db`):

### 1. Donors Table (`donors`)
Holds profile credentials of entities listing surpluses.
- `id`: `INTEGER PRIMARY KEY AUTOINCREMENT`
- `name`: `TEXT NOT NULL`
- `email`: `TEXT UNIQUE NOT NULL`
- `password`: `TEXT NOT NULL`
- `address`: `TEXT NOT NULL`
- `contact`: `TEXT NOT NULL`

### 2. Receivers/NGOs Table (`receivers`)
Profile indices of beneficiary groups.
- `id`: `INTEGER PRIMARY KEY AUTOINCREMENT`
- `name`: `TEXT NOT NULL`
- `email`: `TEXT UNIQUE NOT NULL`
- `password`: `TEXT NOT NULL`
- `org_type`: `TEXT NOT NULL` (NGO, Shelter, Orchard, Individual)
- `address`: `TEXT NOT NULL`
- `contact`: `TEXT NOT NULL`

### 3. Food Donations Table (`donations`)
Indices of active, requested, collected, or expired postings.
- `id`: `INTEGER PRIMARY KEY AUTOINCREMENT`
- `donor_id`: `INTEGER` (References `donors.id` with CASCADE delete)
- `food_name`: `TEXT NOT NULL`
- `category`: `TEXT NOT NULL` (Veg / Non-Veg)
- `quantity`: `REAL NOT NULL` (in Kilograms)
- `expiry_time`: `TEXT NOT NULL` (format: YYYY-MM-DD HH:MM)
- `pickup_location`: `TEXT NOT NULL`
- `contact_number`: `TEXT NOT NULL`
- `status`: `TEXT DEFAULT 'Available'` (Available, Requested, Collected, Expired)
- `created_at`: `TEXT DEFAULT CURRENT_TIMESTAMP`

### 4. Food Requests Table (`requests`)
Tracks claims logged by receivers.
- `id`: `INTEGER PRIMARY KEY AUTOINCREMENT`
- `donation_id`: `INTEGER` (References `donations.id`)
- `receiver_id`: `INTEGER` (References `receivers.id`)
- `status`: `TEXT DEFAULT 'Pending'` (Pending, Approved, Rejected, Collected)
- `requested_at`: `TEXT DEFAULT CURRENT_TIMESTAMP`

### 5. Collection History Table (`collection_history`)
Archived audits of completed handovers.
- `id`: `INTEGER PRIMARY KEY AUTOINCREMENT`
- `request_id`: `INTEGER` (References `requests.id`)
- `donation_id`: `INTEGER` (References `donations.id`)
- `receiver_id`: `INTEGER` (References `receivers.id`)
- `collected_at`: `TEXT DEFAULT CURRENT_TIMESTAMP`
- `remarks`: `TEXT` (Feedback logs)

---

## 7. System Flow & Diagrams

### Core Logic Lifecyle Flowchart
```
[Donor Login] ──> [List Food Donation] ──> [Saved in SQLite (Available)]
                                                   │
[Receiver Portal] <── [Calculate priority score] ◄─┘
       │                          │
       ▼                          ▼
 [Search & Filters]     [Display prioritized Feed]
       │
       ▼
 [Claim / Request] ──> [Donations status = 'Requested']
                               │
                               ▼
 [Mark Collected] ───> [Donation & Request = 'Collected']
                       [Added to Collection History]
```

### Use Case Diagram Blueprint
- **Food Donor (Actor)**: Register account, login validate, post excess food quantities, specify pickup spots, track historical postings.
- **NGO / Receiver (Actor)**: Register beneficiary category, search directory listings, filter category, view AI prioritized recommendations, claim/request food item, mark as collected, input distribution feedback.
- **System Administrator / Public Auditor (Actor)**: Review collective statistics, pull daily report logs, export delivery logs, review expired listings.

---

## 8. AI Priority Score Mechanics
The AI recommendation engine leverages a rule-based multi-factor prioritization matrix. Elements are calculated out of 100 possible points:

$$\text{Priority Score} = \text{Expiry Weight (50pts)} + \text{Quantity Weight (15pts)} + \text{Demand Weight (15pts)} + \text{Distance Weight (20pts)}$$

1. **Expiry Weight (Max 50 points)**:
   - Expiry hour limits: Less than 3 hours left = 50 pts, 3-8 hours = 40 pts, 8-18 hours = 25 pts, >18 hours = 10 pts. Expired items are ignored (0 points total).
2. **Quantity Weight (Max 15 points)**:
   - Weight threshold: $\ge$ 20 kg = 15 pts, 10-20 kg = 10 pts, 5-10 kg = 5 pts, <5 kg = 2 pts.
3. **Demand Weight (Max 15 points)**:
   - Vegetarion items receive 15 pts (high demographic compliance), non-veg items receive 10 pts.
4. **Distance Weight (Max 20 points)**:
   - Specific local strings proximity check. Exact neighborhood match = 20 pts, city-district match = 15 pts, region mismatch = 5 pts.

---

## 9. Planned Future Enhancements
1. **Google Maps Geolocation integration**: Live GPS routing between NGO centres and active donor pickup spots.
2. **SMS Alert system**: Instantly alerts registered nearby shelters when high-priority food is logged.
3. **Thermal Sensor verification**: Integrating sensor scans to guarantee warm/chilled foods remain within food-hygiene safety bounds.

---

## 10. Run and Test the Project
For terminal administrative access:
```bash
python3 python/main.py --cli
```
For Web Interface access:
Launch the main application (the Express server is set to run the Python server internally on 3050 and proxies all UI interactions seamlessly on Port 3000). Refer to the main README index!

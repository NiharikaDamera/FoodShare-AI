import sys
import os
from datetime import datetime, timedelta

# Ensure python folder is in path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import init_db, seed_db, get_connection
import donor
import receiver
import ai
import reports

def print_header(title):
    print("\n" + "=" * 50)
    print(f" {title.upper()} ".center(50, "="))
    print("=" * 50)

def cli_menu():
    init_db()
    seed_db()
    
    while True:
        print_header("FoodShare AI - Main Menu")
        print("1. Database Administration (Init / Seed)")
        print("2. Platform Live Statistics")
        print("3. Register a New Food Donor")
        print("4. Register a New NGO / Receiver")
        print("5. View Available Food (AI Prioritized)")
        print("6. List a New Food Donation (Donor Simulator)")
        print("7. Claim / Request Food (NGO Simulator)")
        print("8. Mark Food as Safely Collected")
        print("9. Generate Daily & Analytical Reports")
        print("0. Exit System")
        
        choice = input("\nEnter your option (0-9): ").strip()
        
        if choice == '1':
            print_header("Database Admin")
            print("1. Re-initialize database tables (Empty)")
            print("2. Seed database tables (Add dummy data)")
            sub_choice = input("Select sub-option (1-2): ").strip()
            if sub_choice == '1':
                init_db()
                print("[✔] Database schema initialized.")
            elif sub_choice == '2':
                seed_db()
                print("[✔] Mock donation and accounts seeded.")
                
        elif choice == '2':
            print_header("Platform Live Stats")
            stats = reports.get_platform_statistics()
            print(f"Total Donations Registered: {stats['total_donations']}")
            print(f"Available Items Now:       {stats['available_donations']}")
            print(f"Items Collected:           {stats['collected_donations']}")
            print(f"Expired Items:             {stats['expired_donations']}")
            print(f"Platform Success Rate:     {stats['success_rate']}%")
            print(f"Total Food Saved (Waste):  {stats['total_waste_saved_kg']} kg")
            print(f"Estimated Meals Provided:  {stats['meals_provided']} meals")
            
        elif choice == '3':
            print_header("Register Donor")
            name = input("Enter Food Donor Name: ")
            email = input("Enter Email Address:  ")
            password = input("Enter Password:       ")
            address = input("Enter Pickup Address: ")
            contact = input("Enter Contact Number: ")
            res = donor.register_donor(name, email, password, address, contact)
            print(f"[{'✔' if res['success'] else '❌'}] {res['message']}")
            
        elif choice == '4':
            print_header("Register NGO")
            name = input("Enter NGO/Receiver Name: ")
            email = input("Enter Email Address:     ")
            password = input("Enter Password:          ")
            org_type = input("Organization Type (NGO/Shelter/etc): ")
            address = input("Enter Office Address:    ")
            contact = input("Enter Contact Number:    ")
            res = receiver.register_receiver(name, email, password, org_type, address, contact)
            print(f"[{'✔' if res['success'] else '❌'}] {res['message']}")
            
        elif choice == '5':
            print_header("AI Recommended Smart Feed")
            rec_id_str = input("Enter Receiver User ID (optional, hit enter to skip): ").strip()
            rec_id = int(rec_id_str) if rec_id_str.isdigit() else None
            
            items = ai.get_prioritized_recommendations(rec_id)
            if not items:
                print("No available, active food items left to claim.")
            else:
                print(f"{'ID':<4} | {'Food Item name':<30} | {'Qty (kg)':<8} | {'AI Score':<8} | {'Urgency':<15}")
                print("-" * 75)
                for item in items:
                    urgency = f"{item['breakdown']['hours_left']} hrs left"
                    print(f"{item['id']:<4} | {item['food_name'][:30]:<30} | {item['quantity']:<8} | {item['priority_score']:<8} | {urgency:<15}")
                    
        elif choice == '6':
            print_header("Post New Food Donation")
            d_id = input("Enter Donor ID (e.g. 1): ").strip()
            if not d_id.isdigit():
                print("[❌] Invalid Donor ID input.")
                continue
            food_name = input("Enter Food Item Name: ")
            category = input("Category (Veg or Non-Veg): ")
            qty = input("Quantity (in kg): ")
            exp_hrs_str = input("Expires in how many hours? ")
            if not exp_hrs_str.isdigit():
                print("[❌] Invalid hour input.")
                continue
                
            expiry = (datetime.now() + timedelta(hours=int(exp_hrs_str))).strftime("%Y-%m-%d %H:%M")
            loc = input("Specific Pickup Location details: ")
            phone = input("Donor Public Contact Number: ")
            
            res = donor.create_donation(int(d_id), food_name, category, qty, expiry, loc, phone)
            print(f"[{'✔' if res['success'] else '❌'}] {res['message']}")
            
        elif choice == '7':
            print_header("NGO Food Request")
            don_id = input("Enter Food Donation ID to claim: ").strip()
            rec_id = input("Enter NGO / Receiver User ID:      ").strip()
            if not don_id.isdigit() or not rec_id.isdigit():
                print("[❌] ID inputs must be numeric.")
                continue
                
            res = receiver.request_food(int(don_id), int(rec_id))
            print(f"[{'✔' if res['success'] else '❌'}] {res['message']}")
            
        elif choice == '8':
            print_header("Mark Food as Collected")
            req_id = input("Enter Food Request ID: ").strip()
            if not req_id.isdigit():
                print("[❌] Request ID must be numeric.")
                continue
            remarks = input("Any Collection feedback/remarks: ")
            res = receiver.mark_collected(int(req_id), remarks)
            print(f"[{'✔' if res['success'] else '❌'}] {res['message']}")
            
        elif choice == '9':
            print_header("Reports Generation")
            print("1. Daily Food Donation Log")
            print("2. Successful Collection History")
            print("3. Food Expiry / Waste Log")
            rep_type = input("Select report to run (1-3): ").strip()
            
            if rep_type == '1':
                print_header("Daily Donations")
                records = reports.generate_daily_donation_report()
                for r in records:
                    print(f"[{r['status']}] {r['food_name']} ({r['quantity']}kg) posted by {r['donor_name']} at {r['created_at']}")
            elif rep_type == '2':
                print_header("Collection History")
                records = reports.generate_collection_report()
                for r in records:
                    print(f"[{r['collected_at']}] {r['food_name']} ({r['quantity']}kg) collected by {r['receiver_name']} ({r['org_type']}). Feedback: {r['remarks']}")
            elif rep_type == '3':
                print_header("Expired / Wasted Listings")
                records = reports.generate_expired_report()
                for r in records:
                    print(f"Expired: {r['food_name']} ({r['quantity']}kg) by {r['donor_name']} (Contact: {r['donor_contact']})")
                    
        elif choice == '0':
            print("Thank you for using FoodShare AI System. Exiting...")
            break
        else:
            print("[❌] Invalid select. Please try again.")

if __name__ == "__main__":
    cli_menu()

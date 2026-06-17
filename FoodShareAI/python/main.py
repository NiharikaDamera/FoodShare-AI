import sys
import os
import json
from datetime import datetime
from urllib.parse import urlparse, parse_qs
from http.server import HTTPServer, BaseHTTPRequestHandler

# Import modules from the local folder
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import init_db, seed_db
import donor
import receiver
import ai
import reports

class FoodShareAPIHandler(BaseHTTPRequestHandler):
    """
    Built-in Python REST API server handler for FoodShare AI.
    Features basic CORS configuration to allow local integration.
    """
    
    def _send_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(200, "OK")
        self._send_cors_headers()
        self.end_headers()

    def _json_response(self, data, status_code=200):
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self._send_cors_headers()
        self.end_headers()
        response_bytes = json.dumps(data).encode("utf-8")
        self.wfile.write(response_bytes)

    def _read_json_body(self):
        content_length = int(self.headers.get('Content-Length', 0))
        if content_length == 0:
            return {}
        body = self.rfile.read(content_length)
        try:
            return json.loads(body.decode('utf-8'))
        except Exception:
            return {}

    def do_GET(self):
        parsed_url = urlparse(self.path)
        path = parsed_url.path
        query_params = parse_qs(parsed_url.query)
        
        # 1. Available Food List with optional filters
        if path == "/api/donations/receiver":
            search = query_params.get("search", [None])[0]
            category = query_params.get("category", [None])[0]
            quantity = query_params.get("quantity", [None])[0]
            location = query_params.get("location", [None])[0]
            availability = query_params.get("availability", [None])[0]
            
            data = receiver.get_available_food(search, category, quantity, location, availability)
            return self._json_response(data)
            
        # 2. Donor specific historical listings
        elif path == "/api/donations/donor":
            donor_id = query_params.get("id", [None])[0]
            if not donor_id:
                return self._json_response({"error": "Missing donor 'id' parameters"}, 400)
            data = donor.get_donor_donations(int(donor_id))
            return self._json_response(data)
            
        # 3. Receiver specific historical claims
        elif path == "/api/requests":
            receiver_id = query_params.get("receiver_id", [None])[0]
            if not receiver_id:
                return self._json_response({"error": "Missing 'receiver_id' parameter"}, 400)
            data = receiver.get_receiver_requests(int(receiver_id))
            return self._json_response(data)
            
        # 4. AI Recommendation listings
        elif path == "/api/recommendations":
            receiver_id = query_params.get("receiver_id", [None])[0]
            rec_id = int(receiver_id) if receiver_id and receiver_id.isdigit() else None
            data = ai.get_prioritized_recommendations(rec_id)
            return self._json_response(data)
            
        # 5. Core Platform Statistics (Total saved, success rates)
        elif path == "/api/reports/stats":
            data = reports.get_platform_statistics()
            return self._json_response(data)
            
        # 6. Daily listings report
        elif path == "/api/reports/daily":
            data = reports.generate_daily_donation_report()
            return self._json_response(data)
            
        # 7. Completed rescues report
        elif path == "/api/reports/collected":
            data = reports.generate_collection_report()
            return self._json_response(data)
            
        # 8. Expired listings report
        elif path == "/api/reports/expired":
            data = reports.generate_expired_report()
            return self._json_response(data)
            
        else:
            return self._json_response({"status": "error", "message": "API endpoint not found"}, 404)

    def do_POST(self):
        parsed_url = urlparse(self.path)
        path = parsed_url.path
        body = self._read_json_body()
        
        # 1. Register Donor
        if path == "/api/register/donor":
            name = body.get("name")
            email = body.get("email")
            password = body.get("password")
            address = body.get("address")
            contact = body.get("contact")
            res = donor.register_donor(name, email, password, address, contact)
            return self._json_response(res)
            
        # 2. Login Donor
        elif path == "/api/login/donor":
            email = body.get("email")
            password = body.get("password")
            res = donor.login_donor(email, password)
            return self._json_response(res)
            
        # 3. Register NGO / Receiver
        elif path == "/api/register/receiver":
            name = body.get("name")
            email = body.get("email")
            password = body.get("password")
            org_type = body.get("org_type", "NGO")
            address = body.get("address")
            contact = body.get("contact")
            res = receiver.register_receiver(name, email, password, org_type, address, contact)
            return self._json_response(res)
            
        # 4. Login Receiver
        elif path == "/api/login/receiver":
            email = body.get("email")
            password = body.get("password")
            res = receiver.login_receiver(email, password)
            return self._json_response(res)
            
        # 5. Donate / List Food item
        elif path == "/api/donate":
            donor_id = body.get("donor_id")
            food_name = body.get("food_name")
            category = body.get("category")
            quantity = body.get("quantity")
            expiry_time = body.get("expiry_time")
            pickup_location = body.get("pickup_location")
            contact_number = body.get("contact_number")
            
            if not donor_id:
                return self._json_response({"success": False, "message": "Missing donor ID metadata"}, 400)
                
            res = donor.create_donation(int(donor_id), food_name, category, quantity, expiry_time, pickup_location, contact_number)
            return self._json_response(res)
            
        # 6. Request/Claim Food item
        elif path == "/api/request":
            donation_id = body.get("donation_id")
            receiver_id = body.get("receiver_id")
            if not donation_id or not receiver_id:
                return self._json_response({"success": False, "message": "Missing food ID or receiver ID details"}, 400)
                
            res = receiver.request_food(int(donation_id), int(receiver_id))
            return self._json_response(res)
            
        # 7. Collect Food item
        elif path == "/api/collect":
            request_id = body.get("request_id")
            remarks = body.get("remarks", "")
            if not request_id:
                return self._json_response({"success": False, "message": "Missing food request ID metadata"}, 400)
                
            res = receiver.mark_collected(int(request_id), remarks)
            return self._json_response(res)
            
        else:
            return self._json_response({"status": "error", "message": "API endpoint not found"}, 404)

def run_server(port=3050):
    init_db()
    seed_db()
    server_address = ('0.0.0.0', port)
    httpd = HTTPServer(server_address, FoodShareAPIHandler)
    print(f"FoodShare AI Python API Backend launched on port {port}...")
    httpd.serve_forever()

if __name__ == "__main__":
    # Check if we should execute in CLI admin menu mode
    if len(sys.argv) > 1 and sys.argv[1] == "--cli":
        from menu import cli_menu
        cli_menu()
    else:
        # Default behavior: run API server
        run_server()

from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import os

# Internal modules
from ai import ai_process
from utils import validate_input
from filter import is_duplicate
from security import encrypt_message

app = Flask(__name__)
CORS(app)

# -----------------------------
# File Path
# -----------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
data_path = os.path.join(BASE_DIR, '../data/incidents.json')


# -----------------------------
# Home Route
# -----------------------------
@app.route('/')
def home():
    return "Community Guardian Backend Running"


# -----------------------------
# Get incidents (LIVE READ)
# -----------------------------
@app.route('/incidents', methods=['GET'])
def get_incidents():
    try:
        with open(data_path) as f:
            incidents = json.load(f)

        location = request.args.get('location')

        if location:
            filtered = [
                i for i in incidents
                if i['location'].lower() == location.lower()
            ]
            return jsonify(filtered)

        return jsonify(incidents)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# -----------------------------
# Main Processing Route
# -----------------------------
@app.route('/process', methods=['POST'])
def process():
    try:
        data = request.json

        #  Validate input
        validate_input(data)

        text = data['description']
        location = data['location']

        print("INPUT:", text)

        #  Always load latest JSON (no stale memory)
        with open(data_path, 'r') as f:
            incidents = json.load(f)

        # Duplicate detection (LESS aggressive)
        existing_texts = [i['description'] for i in incidents]

        if is_duplicate(text, existing_texts, threshold=0.9):
            return jsonify({
                "status": "filtered",
                "message": "Similar report already exists"
            })

        # AI processing
        
        result = ai_process(text, location)
        

        # SAFETY NET (guarantee full response)
        result.setdefault("category", "general")
        result.setdefault("summary", "A safety-related concern has been reported.")
        result.setdefault("actions", [
            "Stay aware of your surroundings",
            "Verify information before acting",
            "Report suspicious activity if needed"
        ])
        result.setdefault("confidence", 0.5)
        result.setdefault("signal", "valid")

        result["location"] = location

        print("FINAL RESULT:", result)

        # Save to JSON
        new_entry = {
            "description": text,
            "location": location,
            "result": result
        }

        incidents.append(new_entry)

        with open(data_path, 'w') as f:
            json.dump(incidents, f, indent=4)

        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 400


# -----------------------------
# Safe Circles 
# -----------------------------
safe_circles = {}

@app.route('/create_circle', methods=['POST'])
def create_circle():
    try:
        data = request.json
        user = data['user']
        members = data['members']

        safe_circles[user] = members

        return jsonify({
            "status": "success",
            "message": "Circle created",
            "members": members
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route('/share_status', methods=['POST'])
def share_status():
    try:
        data = request.json
        user = data['user']
        status = data['status']

        encrypted_status = encrypt_message(status)
        members = safe_circles.get(user, [])

        return jsonify({
            "status": "shared",
            "shared_with": members,
            "encrypted_status": encrypted_status
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 400


# -----------------------------
# Run App
# -----------------------------
if __name__ == '__main__':
    app.run(debug=True)
import os
import requests
import json
import re
from dotenv import load_dotenv

load_dotenv()

HF_API_KEY = os.getenv("HF_API_KEY")

API_URL = "https://api-inference.huggingface.co/models/google/flan-t5-large"

headers = {
    "Authorization": f"Bearer {HF_API_KEY}"
}


def query_huggingface(prompt):
    response = requests.post(
        API_URL,
        headers=headers,
        json={"inputs": prompt},
        timeout=10
    )

    if response.status_code != 200:
        raise Exception(f"HF API error: {response.text}")

    return response.json()


def ai_process(text, location):
    text_lower = text.lower()
    #  NOISE DETECTION
    if any(word in text_lower for word in [
        "frustrated", "angry", "hate", "worst", "annoyed"
    ]) or len(text.split()) < 4:
        return {
            "signal": "noise",
            "category": "general",
            "summary": "This doesn’t seem to describe a specific safety issue.  Try adding more details if needed.",
            "actions": [],
            "confidence": 0.3,
            "location": location
        }

    #  RULE-BASED CLASSIFICATION 
    if any(word in text_lower for word in ["otp", "upi", "fraud", "scam", "payment"]):
        return {
            "signal": "valid",
            "category": "phishing",
            "summary": "There are reports of possible financial scams targeting users.",
            "actions": [
                "Do not share OTP or approve unknown payment requests",
                "Verify the sender before taking action",
                "Enable transaction alerts on your bank account"
            ],
            "confidence": 0.9,
            "location": location
        }

    if any(word in text_lower for word in ["steal", "stolen", "theft", "robbery", "bike", "bikes", "vehicle"]):
        return {
            "signal": "valid",
            "category": "theft",
            "summary": "There are reports of theft incidents in your area.",
            "actions": [
                "Secure your belongings with proper locks",
                "Avoid leaving valuables unattended",
                "Report suspicious activity to authorities"
            ],
            "confidence": 0.9,
            "location": location
        }

    # PROMPT
    prompt = f"""
    Analyze the safety report below and return STRICT JSON only.

    Report:
    "{text}"

    Categories:
    phishing, theft, network_security, general

    Tasks:
    1. Classify category
    2. Write ONE clear summary (not copied from input)
    3. Give EXACTLY 3 specific actions

    Output:
    {{
      "signal": "valid",
      "category": "...",
      "summary": "...",
      "actions": ["...", "...", "..."],
      "confidence": 0.5 to 1.0
    }}

    Return ONLY JSON.
    """

    try:
        result = query_huggingface(prompt)
        output_text = result[0]["generated_text"]

        print("RAW MODEL OUTPUT:", output_text)

        #  ROBUST JSON EXTRACTION
        match = re.search(r"\{.*\}", output_text, re.DOTALL)

        if match:
            parsed = json.loads(match.group(0))

            # STRICT VALIDATION
            required_keys = ["category", "summary", "actions"]

            if not all(k in parsed for k in required_keys):
                raise ValueError("Missing required fields")

            if not isinstance(parsed["actions"], list) or len(parsed["actions"]) != 3:
                raise ValueError("Invalid actions")

            if not parsed["summary"].strip():
                raise ValueError("Empty summary")

            parsed["signal"] = "valid"
            parsed["location"] = location
            parsed["confidence"] = parsed.get("confidence", 0.7)

            return parsed

        raise ValueError("Invalid JSON format")

    except Exception as e:
        print("AI FAILED:", e)

        # STRONG FALLBACK
        return {
            "signal": "valid",
            "category": "general",
            "summary": "A safety-related concern has been reported in your area.",
            "actions": [
                "Stay aware of your surroundings",
                "Verify information before acting",
                "Report unusual activity if necessary"
            ],
            "confidence": 0.5,
            "location": location
        }
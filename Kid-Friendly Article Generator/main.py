import os
import requests
import time
from flask import Flask, request, jsonify
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    print("ERROR: GEMINI_API_KEY not set in .env file.")
    raise Exception("GEMINI_API_KEY missing in .env file.")

app = Flask(__name__)

def build_prompt(grade, subject, topic):
    return (
        f"Role: You are an experienced educational content writer for kids.\n"
        f"User Input:\n"
        f"1. Grade Level: {grade}\n"
        f"2. Subject: {subject}\n"
        f"3. Topic: {topic}\n\n"
        f"Task: Write a short, simple, and engaging article suitable for a {grade} student about \"{topic}\" in the subject of {subject}. "
        f"Keep the language age-appropriate. Avoid complex vocabulary or long sentences. Make it fun and easy to understand."
    )

def call_gemini_api(prompt):
    """Call Gemini API and handle 429 retry logic."""
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"
    headers = {"Content-Type": "application/json"}
    params = {"key": API_KEY}
    payload = {"contents": [{"parts": [{"text": prompt}]}]}

    try:
        response = requests.post(url, headers=headers, params=params, json=payload)
        print("Gemini API status code:", response.status_code)
        print("Gemini API response:", response.text)

        if response.status_code == 429:
            resp_json = response.json()
            retry_info = resp_json.get("error", {}).get("details", [])
            retry_delay = 60 
            for item in retry_info:
                if item.get("@type") == "type.googleapis.com/google.rpc.RetryInfo":
                    delay_str = item.get("retryDelay", "60s")
                    retry_delay = int(delay_str.rstrip("s"))
            print(f"Rate limit hit. Retrying after {retry_delay} seconds...")
            time.sleep(retry_delay)
            response = requests.post(url, headers=headers, params=params, json=payload)
            print("Retry status code:", response.status_code)
            print("Retry response:", response.text)

        return response

    except Exception as e:
        print("Exception when calling Gemini API:", e)
        return None

@app.route('/generate', methods=['POST'])
def generate_article():
    print("Received a request at /generate")
    data = request.get_json()
    print("Request JSON:", data)

    grade = data.get("grade")
    subject = data.get("subject")
    topic = data.get("topic")

    if not (grade and subject and topic):
        print("Missing required fields.")
        return jsonify({"error": "Missing required field(s): grade, subject, topic"}), 400

    prompt = build_prompt(grade, subject, topic)
    print("Constructed prompt:", prompt)

    response = call_gemini_api(prompt)
    if response is None:
        return jsonify({"error": "Request to Gemini API failed unexpectedly"}), 500

    if response.status_code == 200:
        try:
            json_resp = response.json()
            article = json_resp["candidates"][0]["content"]["parts"][0]["text"]
            print("Generated article:", article)
            return jsonify({"article": article}), 200
        except Exception as e:
            print("Error parsing Gemini API response:", e)
            return jsonify({"error": "Error parsing Gemini API response", "details": str(e), "raw_response": response.json()}), 500
    else:
        return jsonify({"error": "Gemini API request failed", "status": response.status_code, "response": response.text}), 500

if __name__ == "__main__":
    print("Starting Flask server at http://localhost:5000 ...")
    app.run(port=5000, debug=True)

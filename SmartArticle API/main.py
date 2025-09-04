import os
import json
import re
import requests
from flask import Flask, request, jsonify
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)

API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise Exception("GEMINI_API_KEY missing in .env file.")

# --- Validation Helpers ---
def is_valid_text(value):
    """Allow strings 2–100 chars, strip spaces."""
    return isinstance(value, str) and 2 <= len(value.strip()) <= 100

def is_valid_grade_level(value):
    """
    Allow grade_level as either:
    - int (positive), or
    - string (2–100 chars)
    """
    if isinstance(value, int):
        return value > 0
    if isinstance(value, str):
        return 2 <= len(value.strip()) <= 100
    return False

def is_valid_int(value):
    """Allow only positive integers."""
    try:
        value = int(value)
        return value > 0
    except:
        return False

# --- Prompt Builder ---
def build_article_prompt(grade_level, subject, topic, difficulty_level, length):
    try:
        with open("article_prompt.txt", "r", encoding="utf-8") as f:
            template = f.read()
        return template.format(
            grade_level=grade_level,
            subject=subject,
            topic=topic,
            difficulty_level=difficulty_level,
            length=length
        )
    except FileNotFoundError:
        raise Exception("Prompt file not found.")
    except Exception as e:
        raise Exception(f"Error loading prompt: {e}")

# --- Clean Gemini Response ---
def clean_gemini_response(text):
    """Remove markdown-style ```json ... ``` fences."""
    cleaned = re.sub(r"```json\s*", "", text)
    cleaned = re.sub(r"\s*```", "", cleaned)
    return cleaned.strip()

# --- Call Gemini API ---
def call_gemini(prompt):
    url = "https://generativelanguage.googleapis.com/v1/models/gemini-1.5-flash:generateContent"
    headers = {"Content-Type": "application/json"}
    params = {"key": API_KEY}
    data = {"contents": [{"parts": [{"text": prompt}]}]}

    try:
        response = requests.post(url, headers=headers, params=params, json=data, timeout=20)
    except requests.exceptions.RequestException as e:
        return {"error": "Failed to reach Gemini API", "details": str(e)}

    if response.status_code == 200:
        try:
            raw = response.json()
            text = raw.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
            if not text.strip():
                return {"error": "Gemini returned empty content."}

            cleaned_text = clean_gemini_response(text)

            # Try JSON first
            try:
                return json.loads(cleaned_text)
            except json.JSONDecodeError:
                # Fallback: return plain text
                return {"text": cleaned_text}

        except Exception as e:
            return {"error": "Unexpected structure in Gemini response", "details": str(e), "raw": response.text}
    else:
        return {"error": "Gemini API request failed", "status_code": response.status_code, "details": response.text}

# --- Routes ---
@app.route("/", methods=["GET"])
def home():
    return "✅ Gemini Article Generator API is running. Use POST /generate-article", 200

@app.route("/generate-article", methods=["POST"])
def generate_article():
    data = request.get_json()

    if not data:
        return jsonify({"error": "Missing JSON body."}), 400

    grade_level = data.get("grade_level")
    subject = data.get("subject")
    topic = data.get("topic")
    difficulty_level = data.get("difficulty_level")
    length = data.get("length")

    if not all([
        is_valid_grade_level(grade_level),
        is_valid_text(subject),
        is_valid_text(topic),
        is_valid_text(difficulty_level),
        is_valid_int(length)
    ]):
        return jsonify({
            "error": "Invalid input. grade_level must be a positive int or string (2–100 chars). "
                     "subject, topic, difficulty_level must be strings (2–100 chars). "
                     "length must be a positive integer."
        }), 400

    try:
        prompt = build_article_prompt(grade_level, subject, topic, difficulty_level, length)
    except Exception as e:
        return jsonify({"error": "Failed to build prompt", "details": str(e)}), 500

    result = call_gemini(prompt)
    return jsonify(result), 200 if "error" not in result else 500

# --- Run App ---
if __name__ == "__main__":
    app.run(debug=True)

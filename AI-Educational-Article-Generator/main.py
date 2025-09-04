import os
import json
import re
import requests
from flask import Flask, request, jsonify
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise Exception("GEMINI_API_KEY missing in .env file.")

def is_valid_string(value):
    return isinstance(value, str) and 2 <= len(value.strip()) <= 100

def is_valid_int(value):
    try:
        value = int(value)
        return value > 0
    except:
        return False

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

def clean_gemini_response(text):
    cleaned = re.sub(r"```(?:json)?\s*", "", text)
    cleaned = re.sub(r"\s*```", "", cleaned)
    cleaned = cleaned.replace("\n", " ")  
    return cleaned.strip()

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
            return json.loads(cleaned_text)

        except json.JSONDecodeError as e:
            return {"error": "Invalid JSON format in Gemini response", "details": str(e), "raw_text": cleaned_text}
        except Exception as e:
            return {"error": "Unexpected structure in Gemini response", "details": str(e), "raw": response.text}
    else:
        return {"error": "Gemini API request failed", "status_code": response.status_code, "details": response.text}

@app.route("/generate-article-get", methods=["GET"])
def generate_article_get():
    grade_level = request.args.get("grade_level", "").strip()
    subject = request.args.get("subject", "").strip()
    topic = request.args.get("topic", "").strip()
    difficulty_level = request.args.get("difficulty_level", "").strip()
    length_raw = request.args.get("length", "").strip()

    if not is_valid_int(length_raw):
        return jsonify({"error": "Length must be a positive integer."}), 400
    length = int(length_raw)

    if not all([is_valid_string(grade_level), is_valid_string(subject), is_valid_string(topic), is_valid_string(difficulty_level)]):
        return jsonify({"error": "grade_level, subject, topic, and difficulty_level must be 2–100 characters."}), 400

    try:
        prompt = build_article_prompt(grade_level, subject, topic, difficulty_level, length)
    except Exception as e:
        return jsonify({"error": "Failed to build prompt", "details": str(e)}), 500

    result = call_gemini(prompt)
    return jsonify(result), 200 if "error" not in result else 500

if __name__ == "__main__":
    app.run(debug=True)

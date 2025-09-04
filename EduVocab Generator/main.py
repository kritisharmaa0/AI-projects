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
    return isinstance(value, str) and re.match(r"^[a-zA-Z0-9\s\-']{2,100}$", value.strip())

def is_valid_int(value):
    try:
        value = int(value)
        return value > 0
    except:
        return False

def build_prompt(grade_level, subject, topic, num_words, difficulty_level):
    """
    Reads the prompt template and replaces placeholders safely without .format()
    """
    try:
        with open("defination_prompt.txt", "r") as f:
            template = f.read()
        prompt = template
        prompt = prompt.replace("{grade_level}", grade_level)
        prompt = prompt.replace("{subject}", subject)
        prompt = prompt.replace("{topic}", topic)
        prompt = prompt.replace("{num_words}", str(num_words))
        prompt = prompt.replace("{difficulty_level}", difficulty_level)
        return prompt
    except FileNotFoundError:
        raise Exception("Prompt file not found.")
    except Exception as e:
        raise Exception(f"Error loading prompt: {e}")

def generate_vocab(prompt):
    url = "https://generativelanguage.googleapis.com/v1/models/gemini-1.5-flash:generateContent"
    headers = {"Content-Type": "application/json"}
    params = {"key": API_KEY}
    data = {"contents": [{"parts": [{"text": prompt}]}]}

    try:
        response = requests.post(url, headers=headers, params=params, json=data, timeout=15)
    except requests.exceptions.RequestException as e:
        return {"error": "Failed to reach Gemini API", "details": str(e)}

    if response.status_code == 200:
        try:
            raw = response.json()
            candidate_text = raw.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")

            if not candidate_text.strip():
                return {"error": "Gemini returned empty content."}

            if candidate_text.strip().startswith("```"):
                candidate_text = re.sub(r"^```(?:json)?\s*", "", candidate_text.strip())
                candidate_text = re.sub(r"\s*```$", "", candidate_text.strip())

            return json.loads(candidate_text)

        except json.JSONDecodeError as e:
            return {
                "error": "Invalid JSON format in Gemini response",
                "details": str(e),
                "raw_text": candidate_text
            }
        except Exception as e:
            return {
                "error": "Unexpected structure in Gemini response",
                "details": str(e),
                "raw": response.text
            }
    else:
        return {
            "error": "Gemini API request failed",
            "status_code": response.status_code,
            "details": response.text
        }

@app.route("/", methods=["GET"])
def home():
    return "Gemini Vocabulary Generator API is running. Use POST /generate-vocabulary", 200

@app.route("/generate-vocabulary", methods=["POST"])
def api_generate_vocab():
    data = request.get_json()

    if not data:
        return jsonify({"error": "Missing JSON body."}), 400

    grade_level = data.get("grade_level")
    subject = data.get("subject")
    topic = data.get("topic")
    num_words = data.get("num_words")
    difficulty_level = data.get("difficulty_level")

    if not all([
        is_valid_string(grade_level),
        is_valid_string(subject),
        is_valid_string(topic),
        is_valid_string(difficulty_level),
        is_valid_int(num_words)
    ]):
        return jsonify({
            "error": "Invalid input. Ensure grade_level, subject, topic, and difficulty_level are strings (2–100 chars) and num_words is a positive integer."
        }), 400

    try:
        prompt = build_prompt(grade_level, subject, topic, num_words, difficulty_level)
    except Exception as e:
        return jsonify({"error": "Failed to build prompt", "details": str(e)}), 500

    result = generate_vocab(prompt)
    return jsonify(result), 200 if "error" not in result else 500

if __name__ == "__main__":
    app.run(debug=True)

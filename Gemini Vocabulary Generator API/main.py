import os
import re
import json
import requests
from flask import Flask, request, jsonify
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)

API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise Exception("GEMINI_API_KEY missing in .env file.")


def is_valid_string(value):
    return isinstance(value, str) and re.match(r"^[a-zA-Z0-9\s\-']+$", value.strip())


def is_valid_int(value):
    try:
        return int(value) > 0
    except:
        return False


def build_vocab_prompt(grade_level, subject, topic, num_words, difficulty_level):
    """
    Reads the prompt template and replaces placeholders safely without .format() issues
    """
    try:
        with open("defination_prompt.txt", "r", encoding="utf-8") as file:
            template = file.read()

        if not all(map(is_valid_string, [grade_level, subject, topic, difficulty_level])):
            return None
        if not is_valid_int(num_words):
            return None

        prompt = template
        prompt = prompt.replace("{grade_level}", grade_level)
        prompt = prompt.replace("{subject}", subject)
        prompt = prompt.replace("{topic}", topic)
        prompt = prompt.replace("{num_words}", str(num_words))
        prompt = prompt.replace("{difficulty_level}", difficulty_level)
        return prompt

    except FileNotFoundError:
        raise Exception("Prompt file not found: defination_prompt.txt")
    except Exception as e:
        raise Exception(f"Error loading prompt: {e}")


def call_gemini(prompt):
    url = "https://generativelanguage.googleapis.com/v1/models/gemini-1.5-flash:generateContent"
    headers = {"Content-Type": "application/json"}
    params = {"key": API_KEY}
    data = {"contents": [{"parts": [{"text": prompt}]}]}

    try:
        response = requests.post(url, headers=headers, params=params, json=data, timeout=15)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        return {"error": "Failed to reach Gemini API", "details": str(e)}

    try:
        text = response.json()["candidates"][0]["content"]["parts"][0]["text"]
        return text.strip()
    except Exception as e:
        return {"error": "Failed to parse Gemini output", "details": str(e)}


@app.route("/", methods=["GET"])
def index():
    return "Gemini Vocabulary Generator API is running. Use POST /generate-vocabulary with JSON body."


@app.route("/generate-vocabulary", methods=["POST"])
def generate_vocab():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Missing JSON body"}), 400

    grade_level = data.get("grade_level")
    subject = data.get("subject")
    topic = data.get("topic")
    num_words = data.get("num_words")
    difficulty_level = data.get("difficulty_level")

    prompt = build_vocab_prompt(grade_level, subject, topic, num_words, difficulty_level)
    if not prompt:
        return jsonify({"error": "Invalid input provided"}), 400

    gemini_output = call_gemini(prompt)
    if not gemini_output or isinstance(gemini_output, dict) and "error" in gemini_output:
        return jsonify({"error": "No response or invalid response from Gemini", "details": gemini_output}), 500

    try:
        clean_output = gemini_output.replace("“", "\"").replace("”", "\"").replace("‘", "'").replace("’", "'")
        json_match = re.search(r"\{.*\}", clean_output, re.DOTALL)
        if not json_match:
            raise ValueError("No valid JSON found in Gemini output")

        parsed = json.loads(json_match.group())
        return jsonify(parsed)

    except Exception as e:
        return jsonify({
            "error": "Failed to parse Gemini response",
            "details": str(e),
            "raw_output": gemini_output[:300]
        }), 500


if __name__ == "__main__":
    app.run(debug=True)

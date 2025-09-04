from flask import Flask, request, jsonify
import re
import os
import html
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-2.5-flash")
chat = model.start_chat(history=[])

app = Flask(__name__)

user_context = {
    "name": None,
    "last_topic": None
}

def clean_response(text):
    text = html.unescape(text)

    text = re.sub(r"[*_]{1,2}(.*?)?[*_]{1,2}", r"\1", text)

    text = text.replace("\\n", " ").replace("\n", " ").replace("\\", " ")

    text = re.sub(r"\s{2,}", " ", text)

    return text.strip()

def get_gemini_response(user_message):
    try:
        response = chat.send_message(user_message)
        return clean_response(response.text.strip())
    except Exception as e:
        return f"Sorry, Gemini had an issue: {str(e)}"

@app.route('/chat', methods=['POST'])
def chat_handler():
    data = request.get_json()
    user_message = data.get("message", "").strip()
    user_message_lower = user_message.lower()

    name_match = re.search(r"(my name is|i am|this is)\s+([a-z]+)", user_message_lower)
    if name_match:
        name = name_match.group(2).capitalize()
        user_context["name"] = name
        return jsonify({"response": f"Hi {name}, how can I help you today?"})

    if "who are you" in user_message_lower:
        return jsonify({"response": f"I'm Sprite Helper Bot, {user_context['name'] or 'friend'}! Ask me anything."})

    if "who am i" in user_message_lower:
        if user_context["name"]:
            return jsonify({"response": f"You told me your name is {user_context['name']} 😊"})
        else:
            return jsonify({"response": "I don't know your name yet. What's your name?"})

    if "forever" in user_message_lower:
        user_context["last_topic"] = "loops"
        return jsonify({"response": "'Forever' makes the sprite spin endlessly—no stop!"})
    elif "repeat" in user_message_lower or "stop" in user_message_lower:
        user_context["last_topic"] = "loops"
        return jsonify({"response": "Correct! Using 'repeat 12' limits the loop and stops spinning."})
    elif "why" in user_message_lower and "forever" in user_message_lower:
        user_context["last_topic"] = "loops"
        return jsonify({"response": "Using 'forever' without condition can cause infinite loops or crashes."})

    reply = get_gemini_response(user_message)
    if user_context["name"]:
        reply = f"{user_context['name']}, {reply}"
    return jsonify({"response": reply})

if __name__ == '__main__':
    app.run(debug=True)

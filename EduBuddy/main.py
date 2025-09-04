from flask import Flask, request, jsonify
from utils.memory import update_memory, get_recent_context, set_last_topic, get_last_topic
from utils.gemini import classify_question, generate_response

app = Flask(__name__)

CORRECTIONS = {"logn": "login", "chmpvn": "ChimpVine"}

def autocorrect(text):
    for typo, correct in CORRECTIONS.items():
        if typo in text.lower():
            return text.replace(typo, correct)
    return text

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
    session_id = data.get("session_id")
    user_input = autocorrect(data.get("user_input", "").lower())

    if not session_id or not user_input:
        return jsonify({"error": "Missing session_id or user_input"}), 400

    followups = ["tell me more", "more info", "elaborate", "continue", "what did i ask u in the first?", "what did i ask first?"]
    if user_input in followups:
        previous_context = get_recent_context(session_id)
        if previous_context:
            user_input = f"Remind me of the earlier conversation: {previous_context}"
        else:
            return jsonify({"response": "No previous context available."})

    classification = classify_question(user_input)

    if classification not in ["educational", "knowledge-based"] and not get_recent_context(session_id):
        return jsonify({"response": "This chatbot only responds to educational or knowledge-based questions."})

    update_memory(session_id, user_input)
    set_last_topic(session_id, user_input)
    context = get_recent_context(session_id)

    prompt = f"""
You are a friendly and intelligent educational assistant.
Answer the following clearly and helpfully. Expand with examples or related facts if helpful.

User Question: {user_input}
Conversation Context: {context}

Answer:
"""

    response = generate_response(prompt)
    return jsonify({"response": response})

if __name__ == "__main__":
    app.run(port=5000, debug=True)

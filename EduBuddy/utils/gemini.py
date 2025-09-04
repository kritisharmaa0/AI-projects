import os
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-1.5-flash")

def classify_question(question: str) -> str:
    prompt = f"""
Classify the following question strictly as either:
- educational
- knowledge-based
- off-topic
Only respond with one of the above words.

Question: {question}
"""
    response = model.generate_content(prompt)
    return response.text.strip().lower()

def generate_response(prompt: str) -> str:
    response = model.generate_content(prompt)
    return response.text.strip()

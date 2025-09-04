import gspread
import json
import re
import io
import os
import time
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID")
OAUTH_CLIENT_FILE = os.getenv("OAUTH_CLIENT_FILE")  
SHARED_DRIVE_FOLDER_ID = os.getenv("SHARED_DRIVE_FOLDER_ID")
PROMPT_FILE = "prompt.txt"

if not all([GEMINI_API_KEY, GOOGLE_SHEET_ID, OAUTH_CLIENT_FILE, SHARED_DRIVE_FOLDER_ID]):
    raise ValueError("Check .env: GEMINI_API_KEY, GOOGLE_SHEET_ID, OAUTH_CLIENT_FILE, SHARED_DRIVE_FOLDER_ID must be set.")

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel(model_name="models/gemini-2.5-flash")

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

flow = InstalledAppFlow.from_client_secrets_file(OAUTH_CLIENT_FILE, SCOPES)
creds = flow.run_local_server(port=0)

client = gspread.authorize(creds)
sheet = client.open_by_key(GOOGLE_SHEET_ID).sheet1

drive_service = build("drive", "v3", credentials=creds)

raw_topics = sheet.col_values(1)[1:]
topics = [re.sub(r"\*+", "", t).strip() for t in raw_topics if t.strip()]

def build_prompt(topic):
    with open(PROMPT_FILE, "r", encoding="utf-8") as f:
        template = f.read()
    return template.replace("{topic}", topic)

def clean_text(text):
    if not text:
        return ""
    text = text.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    text = re.sub(r"\*+", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()

def extract_json(raw_text):
    raw_text = clean_text(raw_text)
    match = re.search(r"\{[\s\S]+\}", raw_text)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError as e:
            print("JSON parsing error:", e)
            return None
    return None

def upload_json_to_drive(filename, data):
    """Uploads JSON to Shared Drive folder and returns a shareable link"""
    file_metadata = {
        "name": filename,
        "parents": [SHARED_DRIVE_FOLDER_ID],
        "mimeType": "application/json"
    }
    media = MediaIoBaseUpload(
        io.BytesIO(json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")),
        mimetype="application/json"
    )
    file = drive_service.files().create(
        body=file_metadata,
        media_body=media,
        fields="id",
        supportsAllDrives=True
    ).execute()
    file_id = file.get("id")
    drive_service.permissions().create(
        fileId=file_id,
        body={"role": "reader", "type": "anyone"},
        supportsAllDrives=True
    ).execute()
    return f"https://drive.google.com/file/d/{file_id}/view?usp=sharing"

def generate_with_retry(prompt, retries=3, delay=5):
    """Retry Gemini API call if server error occurs"""
    for attempt in range(1, retries + 1):
        try:
            response = model.generate_content(prompt)
            return response
        except Exception as e:
            print(f"Attempt {attempt} failed: {e}")
            if attempt < retries:
                print(f"Retrying in {delay} seconds...")
                time.sleep(delay)
            else:
                raise

for idx, topic in enumerate(topics, start=2):
    print(f"\nGenerating article for: {topic}")
    try:
        prompt = build_prompt(topic)
        response = generate_with_retry(prompt)

        if not response.candidates or not response.candidates[0].content.parts:
            raise ValueError("Empty response from Gemini")

        raw_text = response.candidates[0].content.parts[0].text.strip()
        data = extract_json(raw_text)

        if not data or "article" not in data:
            raise ValueError("Failed to parse JSON with 'article' key from Gemini response")

        for key in ["title", "introduction", "body", "conclusion"]:
            if key in data["article"]:
                data["article"][key] = clean_text(data["article"].get(key, ""))

        sheet.update_cell(idx, 2, data["article"].get("introduction", ""))
        sheet.update_cell(idx, 3, data["article"].get("body", ""))
        sheet.update_cell(idx, 4, data["article"].get("conclusion", ""))

        filename = f"{topic.replace(' ', '_')}.json"
        link = upload_json_to_drive(filename, data)
        sheet.update_cell(idx, 5, link)

    except Exception as e:
        print(f"Error for topic '{topic}': {e}")
        print(f"Prompt used:\n{prompt}\n")
        sheet.update_cell(idx, 2, "Error generating content.")
        sheet.update_cell(idx, 3, "")
        sheet.update_cell(idx, 4, "")
        sheet.update_cell(idx, 5, "")

print("\n All articles generated and JSON links updated in spreadsheet.")

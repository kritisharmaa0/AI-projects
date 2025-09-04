import os
import json
import time
import gspread
from dotenv import load_dotenv
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaInMemoryUpload
import google.generativeai as genai

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GOOGLE_SHEET_URL = os.getenv("GOOGLE_SHEET_URL")
GOOGLE_DRIVE_FOLDER_ID = os.getenv("GOOGLE_DRIVE_FOLDER_ID")
OAUTH_CREDENTIALS_FILE = os.getenv("OAUTH_CREDENTIALS_FILE")  # <-- update .env
SPREADSHEET_ID = os.getenv("SPREADSHEET_ID")
PROMPT_FILE = "quiz_prompt.txt"

if not all([GEMINI_API_KEY, GOOGLE_SHEET_URL, OAUTH_CREDENTIALS_FILE]):
    print(" Missing one or more required .env values.")
    exit(1)

try:
    with open(PROMPT_FILE, "r", encoding="utf-8") as file:
        prompt_template = file.read()
    print("Prompt template loaded.")
except Exception as e:
    print(f"Failed to load prompt file: {e}")
    exit(1)

SCOPES = [
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/spreadsheets"
]

def get_credentials():
    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                OAUTH_CREDENTIALS_FILE, SCOPES
            )
            creds = flow.run_local_server(port=0)
        with open("token.json", "w") as token:
            token.write(creds.to_json())
    return creds

try:
    creds = get_credentials()
    client = gspread.authorize(creds)
    sheet = client.open_by_url(GOOGLE_SHEET_URL).sheet1
    print("Connected to Google Sheet.")
except Exception as e:
    print(f"Google Sheets auth failed: {e}")
    exit(1)

try:
    drive_service = build("drive", "v3", credentials=creds)
    print("Google Drive API initialized.")
except Exception as e:
    print(f"Drive API setup failed: {e}")
    exit(1)

try:
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel("gemini-1.5-flash")
    print("Gemini API configured.")
except Exception as e:
    print(f"Gemini config failed: {e}")
    exit(1)

rows = sheet.get_all_values()
header = rows[0]
data = rows[1:]

for i, row in enumerate(data, start=2):  
    if len(row) < 5:
        continue

    topic, grade, subject, language, num_questions = row[:5]

    prompt = (
        prompt_template
        .replace("{topic}", topic)
        .replace("{grade}", grade)
        .replace("{subject}", subject)
        .replace("{language}", language)
        .replace("{number_of_questions}", num_questions)
    )

    try:
        response = model.generate_content(prompt)
        content = response.text.strip()

        json_start = content.find('{')
        json_end = content.rfind('}') + 1
        json_str = content[json_start:json_end]
        quiz_data = json.loads(json_str)

        formatted = json.dumps(quiz_data, indent=2, ensure_ascii=False)

        sheet.update_cell(i, 6, formatted)

        file_metadata = {
            "name": f"{topic}_quiz.json",
            "parents": [GOOGLE_DRIVE_FOLDER_ID],
            "mimeType": "application/json"
        }
        media = MediaInMemoryUpload(formatted.encode("utf-8"), mimetype="application/json")

        file = drive_service.files().create(
            body=file_metadata,
            media_body=media,
            fields="id,webViewLink"
        ).execute()

        file_link = file.get("webViewLink")
        sheet.update_cell(i, 7, file_link)

        print(f"Row {i}: Quiz generated and saved for topic '{topic}'")

        time.sleep(1)

    except Exception as e:
        sheet.update_cell(i, 6, f"{str(e)}")
        sheet.update_cell(i, 7, "Error")
        print(f"Row {i}: {e}")

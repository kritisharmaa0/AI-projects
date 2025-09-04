import os
import gspread
from dotenv import load_dotenv
from oauth2client.service_account import ServiceAccountCredentials

load_dotenv()

SPREADSHEET_URL = os.getenv("SPREADSHEET_URL")
CREDENTIALS_PATH = os.getenv("CREDENTIALS_PATH")

if not CREDENTIALS_PATH or not os.path.exists(CREDENTIALS_PATH):
    raise Exception("CREDENTIALS_PATH is missing or invalid")
if not SPREADSHEET_URL:
    raise Exception("SPREADSHEET_URL is missing")

scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_PATH, scope)
client = gspread.authorize(creds)

try:
    spreadsheet_id = SPREADSHEET_URL.split("/d/")[1].split("/")[0]
except IndexError:
    raise Exception("Invalid SPREADSHEET_URL format")

sheet = client.open_by_key(spreadsheet_id).sheet1
knowledge_data = sheet.get_all_records()

def search_knowledge_base(query):
    query_lower = query.lower()
    matches = []
    for row in knowledge_data:
        for value in row.values():
            if query_lower in str(value).lower():
                matches.append(row)
                break
    return matches if matches else None

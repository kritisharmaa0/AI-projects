import os
import gspread
from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

load_dotenv()
SPREADSHEET_URL = os.getenv("SPREADSHEET_URL")
OAUTH_CREDENTIALS_FILE = os.getenv("OAUTH_CREDENTIALS_FILE")

if not SPREADSHEET_URL or not OAUTH_CREDENTIALS_FILE:
    raise ValueError(" Missing SPREADSHEET_URL or OAUTH_CREDENTIALS_FILE in .env")

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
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

creds = get_credentials()
client = gspread.authorize(creds)

sheet = client.open_by_url(SPREADSHEET_URL).sheet1

data = sheet.get_all_values()

for i in range(1, len(data)):  
    try:
        num_a = int(data[i][0])
        num_b = int(data[i][1])
        operator = data[i][2].strip().lower()

        if operator == "add":
            result = num_a + num_b
        elif operator == "sub":
            result = num_a - num_b
        elif operator == "mul":
            result = num_a * num_b
        elif operator == "div":
            result = round(num_a / num_b, 2) if num_b != 0 else "Error"
        else:
            result = "Invalid op"
    except Exception as e:
        result = f"Error: {e}"

    sheet.update_cell(i + 1, 4, str(result))

print(" Sheet updated successfully.")

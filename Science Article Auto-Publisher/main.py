import json
import gspread
import os
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

# ------------------------------
# Configurable variables
# ------------------------------
sheet_id = "17LdciUJZBLe2LyVpw58kFIvF0B3YHmV1NSfB3CFsaEU"  # your spreadsheet ID
CLIENT_SECRET_FILE = "Science Article Auto-Publisher.json"  # make sure the file exists
TOKEN_FILE = "token.json"
scope = ["https://www.googleapis.com/auth/spreadsheets",
         "https://www.googleapis.com/auth/drive"]

# ------------------------------
# OAuth authentication
# ------------------------------
if os.path.exists(TOKEN_FILE):
    creds = Credentials.from_authorized_user_file(TOKEN_FILE, scope)
else:
    flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRET_FILE, scope)
    creds = flow.run_local_server(port=0)
    with open(TOKEN_FILE, "w") as token:
        token.write(creds.to_json())

# Authorize client
client = gspread.authorize(creds)

# ------------------------------
# Open the Google Sheet
# ------------------------------
try:
    sheet = client.open_by_key(sheet_id).get_worksheet(0)
except gspread.SpreadsheetNotFound:
    print("Spreadsheet not found! Check the sheet ID and make sure your Google account has access.")
    exit(1)

# ------------------------------
# Add header row
# ------------------------------
sheet.update('A1', [['Topic', 'Introduction', 'Body', 'Conclusion', 'JSON Output']])

# ------------------------------
# Topics and article generation
# ------------------------------
topics = [
    "The Water Cycle",
    "Photosynthesis",
    "Solar System",
    "States of Matter",
    "Plant Life Cycle",
    "Food Chain",
    "Weather and Climate",
    "Human Digestive System",
    "Electricity and Circuits",
    "Natural Resources"
]

def generate_article(topic):
    introduction = f"{topic} is an important topic that helps us understand the world around us."

    if topic == "The Water Cycle":
        body = ("The water cycle shows how water moves around our Earth. Water evaporates from oceans and lakes, "
                "forms clouds in the sky, and then falls as rain or snow. This cycle helps plants grow and fills our rivers.")
        conclusion = "The water cycle is always happening and is important for life on Earth."

    elif topic == "Photosynthesis":
        body = ("Photosynthesis is how plants make their food. They use sunlight, water, and air to create energy. "
                "This process also gives us the oxygen we need to breathe.")
        conclusion = "Photosynthesis keeps plants and animals alive by giving food and clean air."

    elif topic == "Solar System":
        body = ("The solar system is made of the Sun and all the planets that move around it. Earth is one of those planets. "
                "The Sun gives light and heat to all the planets.")
        conclusion = "Our solar system is just one small part of space, but it's our home!"

    elif topic == "States of Matter":
        body = ("Everything around us is made of matter. Matter can be solid, liquid, or gas. Ice is solid, water is liquid, and steam is gas. "
                "These states can change when we heat or cool them.")
        conclusion = "Understanding the states of matter helps us learn how things work in science and everyday life."

    elif topic == "Plant Life Cycle":
        body = ("The plant life cycle shows how a plant grows from a seed into a full plant. First, the seed germinates. Then, it grows roots, a stem, and leaves. "
                "After that, it grows flowers, which can make new seeds. The cycle then begins again.")
        conclusion = "The plant life cycle helps us understand how plants grow and how nature renews itself."

    elif topic == "Food Chain":
        body = ("A food chain shows how each living thing gets its food. It starts with plants, which are eaten by herbivores, "
                "and then carnivores eat the herbivores. Each step in the chain helps keep nature balanced.")
        conclusion = "Food chains show how all living things are connected and depend on each other for survival."

    elif topic == "Weather and Climate":
        body = ("Weather is what happens outside every day, like sunshine, rain, or snow. Climate is the usual weather in a place over many years. "
                "Both help us understand our environment and how to prepare for changes.")
        conclusion = "Learning about weather and climate helps us stay safe and understand nature better."

    elif topic == "Human Digestive System":
        body = ("The human digestive system breaks down the food we eat so our body can use it for energy. It starts in the mouth and goes through the stomach and intestines. "
                "Each part helps turn food into nutrients.")
        conclusion = "The digestive system is very important for keeping our bodies strong and healthy."

    elif topic == "Electricity and Circuits":
        body = ("Electricity is the energy that powers lights, fans, and computers. A circuit is a path that electricity follows. "
                "Switches can open and close circuits to control the flow of electricity.")
        conclusion = "Understanding circuits helps us use electricity safely and wisely."

    elif topic == "Natural Resources":
        body = ("Natural resources are things we get from nature, like water, air, sunlight, soil, and minerals. "
                "We use them to live, grow food, and make products. Some resources can run out, so we must use them carefully.")
        conclusion = "Natural resources are gifts from Earth, and we must protect them for the future."

    else:
        body = f"{topic} is a fascinating subject. Learning about it helps us grow our knowledge."
        conclusion = f"Studying {topic} helps students become more curious and informed."

    return introduction, body, conclusion

# ------------------------------
# Write topics and articles to Google Sheets
# ------------------------------
for i, topic in enumerate(topics, start=2):
    intro, body, conclusion = generate_article(topic)
    json_output = json.dumps({
        "topic": topic,
        "article": {
            "introduction": intro,
            "body": body,
            "conclusion": conclusion
        }
    }, ensure_ascii=False)

    sheet.update(f'A{i}:E{i}', [[topic, intro, body, conclusion, json_output]])
    print(f"Written: {topic}")

print("All data written to Google Sheets successfully.")

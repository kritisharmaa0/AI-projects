import requests
from bs4 import BeautifulSoup
import sqlite3
import csv
import json

BASE_URL = "http://books.toscrape.com/catalogue/page-{}.html"
books = []

for page in range(1, 4):  
    url = BASE_URL.format(page)
    response = requests.get(url)
    soup = BeautifulSoup(response.text, "html.parser")

    for book in soup.select("article.product_pod"):
        title = book.h3.a["title"]
        price = book.select_one(".price_color").text.strip()
        rating = book.p["class"][1]  
        availability = book.select_one(".availability").text.strip()

        books.append((title, price, rating, availability))

print(f"Scraped {len(books)} books.")

conn = sqlite3.connect("books.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    price TEXT,
    rating TEXT,
    availability TEXT
)
""")

cur.executemany("INSERT INTO books (title, price, rating, availability) VALUES (?, ?, ?, ?)", books)
conn.commit()

print("Data inserted into SQLite database.")

cur.execute("SELECT * FROM books")
rows = cur.fetchall()

with open("books.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["ID", "Title", "Price", "Rating", "Availability"])
    writer.writerows(rows)

print("Exported data to books.csv")

data = []
for row in rows:
    data.append({
        "id": row[0],
        "title": row[1],
        "price": row[2],
        "rating": row[3],
        "availability": row[4]
    })

with open("books.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=4)

print("Exported data to books.json")

conn.close()

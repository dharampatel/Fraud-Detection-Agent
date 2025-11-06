import os
import sqlite3

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

# Get absolute path to the project root (Finance-App)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Build the database path relative to project root
DB_PATH = os.path.join(BASE_DIR, "db", "finance.db")


GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY')

llm = ChatGoogleGenerativeAI(model='gemini-2.5-flash', api_key=GOOGLE_API_KEY)


# Optional: print for debugging
if __name__ == "__main__":
    #print("DB_PATH:", DB_PATH)
    #print("Exists:", os.path.exists(DB_PATH))
    db_path = "/Users/dharmendrapr/Desktop/AUTOGEN/Finance-App/db/finance.db"
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
    print(cur.fetchall())
    conn.close()
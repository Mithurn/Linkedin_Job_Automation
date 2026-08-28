import os
from dotenv import load_dotenv

load_dotenv()

# API Keys
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
LINKEDIN_USERNAME = os.getenv("LINKEDIN_USERNAME")
LINKEDIN_PASSWORD = os.getenv("LINKEDIN_PASSWORD")

if not GEMINI_API_KEY:
    print("Warning: GEMINI_API_KEY not set in .env file")

# Paths
SRC_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SRC_DIR)
DATA_DIR = os.path.join(ROOT_DIR, "data")
RESUMES_DIR = os.path.join(DATA_DIR, "resumes")
CHROME_USER_DATA = os.path.join(DATA_DIR, "chrome_profile")
LOGS_DIR = os.path.join(DATA_DIR, "logs")
HISTORY_FILE = os.path.join(DATA_DIR, "history.json")

os.makedirs(RESUMES_DIR, exist_ok=True)
os.makedirs(LOGS_DIR, exist_ok=True)

# Runtime settings
DRY_RUN = os.getenv("DRY_RUN", "False").lower() in ("1", "true", "yes")
HEADLESS_MODE = os.getenv("HEADLESS_MODE", "False").lower() in ("1", "true", "yes")

try:
    MAX_APPLICATIONS_PER_DAY = int(os.getenv("MAX_APPLICATIONS_PER_DAY", "40"))
except:
    MAX_APPLICATIONS_PER_DAY = 40

SEARCH_QUERIES = [q.strip() for q in os.getenv("SEARCH_QUERIES", "Full Stack,Frontend Intern,Web Developer Intern,React Developer Intern,Node.js Intern").split(",") if q.strip()]
PREFERRED_LOCATIONS = [q.strip() for q in os.getenv("PREFERRED_LOCATIONS", "Chennai,India").split(",") if q.strip()]

print(f"Config loaded from: {ROOT_DIR}")

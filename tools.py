import hashlib, math, os, re, smtplib
from email.message import EmailMessage
from io import BytesIO
from pathlib import Path
from typing import List
from dotenv import load_dotenv
from openai import OpenAI
from pypdf import PdfReader
from pymongo import MongoClient

load_dotenv(dotenv_path=Path(__file__).resolve().parent / ".env", override=True)

groq_client = OpenAI(api_key=os.environ.get("GROQ_API_KEY"), base_url="https://api.groq.com/openai/v1")
db = MongoClient(os.environ.get("MONGODB_URI"))[os.getenv("DB_NAME", "internhub")]
SENDER_EMAIL = os.environ.get("SENDER_EMAIL")
GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD")


# @requires: pdf_bytes is valid non-empty PDF binary data
# @effects: returns extracted and stripped plain text across all pages
def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    reader = PdfReader(BytesIO(pdf_bytes))
    return "\n".join(p.extract_text() or "" for p in reader.pages).strip()


# @requires: text is a str; dims is an int > 0
# @effects: returns an L2-normalized embedding vector of length dims
def compute_embedding(text: str, dims: int = 768) -> List[float]:
    vec = [0.0] * dims
    for tok in re.findall(r"[a-z0-9+#.]+", text.lower()):
        vec[int(hashlib.sha256(tok.encode()).hexdigest(), 16) % dims] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


# @requires: to_email, subject, and body are non-empty str
# @effects: returns True if email was sent via Gmail SMTP SSL; False if credentials/recipient missing
def send_autonomous_email(to_email: str, subject: str, body: str) -> bool:
    if not (SENDER_EMAIL and GMAIL_APP_PASSWORD and to_email):
        return False
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = subject, SENDER_EMAIL, to_email
    msg.set_content(body)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(SENDER_EMAIL, GMAIL_APP_PASSWORD)
        smtp.send_message(msg)
    return True
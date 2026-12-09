"""Settings read from environment variables (see .env.example)."""
import os
import secrets

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PRODUCTION = os.environ.get("PRODUCTION", "").lower() in ("1", "true", "yes")
SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)  # set a fixed value in production
MAX_UPLOAD_MB = 5
ALLOWED_UPLOADS = {".pdf", ".doc", ".docx"}

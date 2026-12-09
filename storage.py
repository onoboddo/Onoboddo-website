"""Private file storage for CVs and attachments.

Default: the files are kept in the database (table `files`), so the site needs
nothing except PostgreSQL and uploads survive restarts on free hosting.
Optional: set SUPABASE_URL and SUPABASE_SERVICE_KEY to keep them in a private
Supabase Storage bucket instead, which saves database space.
"""
import mimetypes
import os

import requests

import db

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_KEY", "")
BUCKET = os.environ.get("SUPABASE_BUCKET", "uploads")
REMOTE = bool(SUPABASE_URL and SUPABASE_KEY)


def _headers():
    return {"Authorization": f"Bearer {SUPABASE_KEY}", "apikey": SUPABASE_KEY}


def save(file, name):
    """Store an uploaded file under `name`. Raises on failure."""
    content_type = mimetypes.guess_type(name)[0] or "application/octet-stream"
    data = file.read()
    if REMOTE:
        resp = requests.post(f"{SUPABASE_URL}/storage/v1/object/{BUCKET}/{name}",
                             headers={**_headers(), "Content-Type": content_type}, data=data, timeout=30)
        resp.raise_for_status()
    else:
        db.insert("files", {"name": name, "content_type": content_type, "data": data})


def load(name):
    """Return (bytes, content type) or None when the file does not exist."""
    name = os.path.basename(name)
    if REMOTE:
        resp = requests.get(f"{SUPABASE_URL}/storage/v1/object/{BUCKET}/{name}", headers=_headers(), timeout=30)
        if resp.status_code != 200:
            return None
        return resp.content, mimetypes.guess_type(name)[0] or "application/octet-stream"
    row = db.one("SELECT content_type, data FROM files WHERE name = %s", [name])
    if not row or row["data"] is None:
        return None
    return bytes(row["data"]), row["content_type"] or "application/octet-stream"

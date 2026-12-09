"""Sign-in, roles, CSRF protection and simple request throttling."""
import functools
import hmac
import secrets
import time

from flask import abort, flash, g, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import db
import i18n
from schema import STAFF_ROLES, can_manage

_hits = {}  # (bucket, ip) -> [timestamps]; in-memory, per server process


def throttled(bucket, limit, seconds):
    """True when this visitor has used up `limit` actions in the last `seconds`."""
    key = (bucket, request.headers.get("X-Forwarded-For", request.remote_addr or "?").split(",")[0].strip())
    now = time.time()
    hits = [t for t in _hits.get(key, []) if now - t < seconds]
    if len(hits) >= limit:
        _hits[key] = hits
        return True
    hits.append(now)
    _hits[key] = hits
    return False


def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(32)
    return session["_csrf"]


def check_csrf():
    if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
        return
    sent = request.form.get("_csrf") or request.headers.get("X-CSRF-Token") or ""
    if not hmac.compare_digest(sent, session.get("_csrf", "")) or not sent:
        abort(400)


def load_user():
    g.user = None
    uid = session.get("uid")
    if uid:
        user = db.one("SELECT id, email, name, role, is_active FROM users WHERE id = %s", [uid])
        if user and user["is_active"]:
            g.user = user
        else:
            session.pop("uid", None)


def is_staff(user=None):
    user = user if user is not None else g.get("user")
    return bool(user and user["role"] in STAFF_ROLES)


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if not g.user:
            flash(i18n.t("Please sign in first."), "info")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def staff_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if not g.user:
            return redirect(url_for("login", next=request.path))
        if not is_staff():
            abort(403)
        return view(*args, **kwargs)

    return wrapped


def require_table(table):
    if not can_manage(g.user, table):
        abort(403)


def hash_password(password):
    return generate_password_hash(password)


def valid_password(password):
    return isinstance(password, str) and len(password) >= 10


def authenticate(email, password):
    user = db.one("SELECT * FROM users WHERE email = %s", [email.strip().lower()])
    if user and user["is_active"] and user["password_hash"] and check_password_hash(user["password_hash"], password):
        return user
    return None


def sign_in(user):
    session.clear()
    session["uid"] = user["id"]
    session.permanent = True
    csrf_token()


def audit(action, table, row_id=None):
    user = g.get("user")
    db.insert("audit_log", {
        "user_email": user["email"] if user else "",
        "action": action, "table_name": table, "row_id": row_id,
    })

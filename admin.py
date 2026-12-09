"""Admin panel: one generic list/create/edit/delete screen per table in schema.py."""
import csv
import datetime
import io
import os
import re
import secrets
import uuid

from flask import Blueprint, Response, abort, flash, g, redirect, render_template, request, url_for

import ai
import auth
import config
import db
import storage
from schema import APPROVERS, TABLES, can_manage

bp = Blueprint("admin", __name__, url_prefix="/admin")
PER_PAGE = 25
MAX_IMAGE_BYTES = 2 * 1024 * 1024
IMAGE_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".gif": "image/gif"}
IMAGE_SIGNATURES = (b"\xff\xd8\xff", b"\x89PNG", b"GIF8", b"RIFF")


def save_image(file):
    """Store an uploaded picture in the image library. Returns (media id, error)."""
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in IMAGE_TYPES:
        return None, "Images must be JPG, PNG, WebP or GIF."
    data = file.read()
    if len(data) > MAX_IMAGE_BYTES:
        return None, "The image is larger than 2 MB. Please reduce it and try again."
    if not data.startswith(IMAGE_SIGNATURES):
        return None, "This file is not a valid image."
    media_id = db.insert("media", {"name": os.path.basename(file.filename)[:120], "content_type": IMAGE_TYPES[ext], "data": data})
    return media_id, None


def save_document(file):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in config.ALLOWED_UPLOADS:
        return None, "Files must be PDF or Word."
    name = uuid.uuid4().hex + ext
    try:
        storage.save(file, name)
    except Exception:
        return None, "The file could not be stored."
    return name, None


def list_columns(spec):
    """Columns to read for list screens: everything except stored file bytes."""
    return ["id", "created_at"] + [f["name"] for f in spec["fields"] if f["kind"] != "blob"]


def slugify(text):
    text = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return text[:80] or "item"


def unique_slug(table, base, row_id=None):
    slug, n = base, 2
    while True:
        other = db.one(f"SELECT id FROM {table} WHERE slug = %s", [slug])
        if not other or other["id"] == row_id:
            return slug
        slug, n = f"{base}-{n}", n + 1


def fk_options(kind):
    table = kind.split(":", 1)[1]
    label = "title" if any(f["name"] == "title" for f in TABLES[table]["fields"]) else "name"
    return [(r["id"], r[label]) for r in db.query(f"SELECT id, {label} FROM {table} ORDER BY id DESC")]


def menu():
    groups = {}
    for name, spec in TABLES.items():
        if can_manage(g.user, name):
            groups.setdefault(spec["group"], []).append((name, spec["label"]))
    return groups


@bp.before_request
def guard():
    if not g.user:
        return redirect(url_for("login", next=request.path))
    if not auth.is_staff():
        abort(403)


@bp.context_processor
def inject():
    return {"admin_menu": menu()}


@bp.route("/")
def dashboard():
    soon = db.query(
        "SELECT id, title, donor, deadline FROM funding_calls WHERE deadline >= %s ORDER BY deadline LIMIT 6", [db.today()]
    ) if can_manage(g.user, "funding_calls") else []
    cards = []
    for table, label, where in [
        ("enquiries", "New enquiries", "status = 'new'"),
        ("experts", "New roster applications", "status = 'new'"),
        ("applications", "Job applications", "1 = 1"),
        ("pledges", "Pledges", "1 = 1"),
        ("projects", "Projects", "1 = 1"),
        ("subscribers", "Subscribers", "1 = 1"),
    ]:
        if can_manage(g.user, table):
            cards.append((table, label, db.scalar(f"SELECT COUNT(*) AS n FROM {table} WHERE {where}")))
    waiting = []
    if g.user["role"] in APPROVERS:
        for table, spec in TABLES.items():
            if any(f["name"] == "published" for f in spec["fields"]):
                n = db.scalar(f"SELECT COUNT(*) AS n FROM {table} WHERE published IS NULL OR published = 0")
                if n:
                    waiting.append((table, spec["label"], n))
    recent = db.query("SELECT * FROM enquiries ORDER BY id DESC LIMIT 6") if can_manage(g.user, "enquiries") else []
    return render_template("admin/dashboard.html", cards=cards, soon=soon, waiting=waiting, recent=recent)


@bp.route("/t/<table>")
def rows(table):
    auth.require_table(table)
    spec = TABLES[table]
    term = request.args.get("q", "").strip()
    page = max(int(request.args.get("page", 1) or 1), 1)
    where, params = "1 = 1", []
    if term and spec["search"]:
        where = "(" + " OR ".join(f"LOWER(COALESCE({c}, '')) LIKE %s" for c in spec["search"]) + ")"
        params = [f"%{term.lower()}%"] * len(spec["search"])
    total = db.scalar(f"SELECT COUNT(*) AS n FROM {table} WHERE {where}", params)
    if request.args.get("export") == "csv":
        cols = ["id"] + [f["name"] for f in spec["fields"] if f["kind"] not in ("password", "blob")] + ["created_at"]
        data = db.query(f"SELECT {', '.join(cols)} FROM {table} WHERE {where} ORDER BY {spec['order']}", params)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(cols)
        for r in data:
            writer.writerow([r.get(c, "") for c in cols])
        auth.audit("export", table)
        return Response(out.getvalue(), mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename={table}.csv"})
    data = db.query(
        f"SELECT {', '.join(list_columns(spec))} FROM {table} WHERE {where} ORDER BY {spec['order']} LIMIT %s OFFSET %s",
        params + [PER_PAGE, (page - 1) * PER_PAGE],
    )
    labels = {f["name"]: f for f in spec["fields"]}
    fk_names = {}
    for col in spec["list"]:
        f = labels.get(col)
        if f and f["kind"].startswith("fk:"):
            fk_names[col] = dict(fk_options(f["kind"]))
    return render_template(
        "admin/list.html", table=table, spec=spec, rows=data, term=term, page=page, total=total,
        pages=max((total - 1) // PER_PAGE + 1, 1), labels=labels, fk_names=fk_names,
    )


def read_form(table, spec, existing=None):
    """Turn the submitted form into a dict of column values, with validation."""
    data, errors = {}, []
    for f in spec["fields"]:
        name, kind = f["name"], f["kind"]
        raw = request.form.get(name, "").strip()
        if kind == "bool":
            value = 1 if request.form.get(name) else 0
        elif kind == "int" or kind.startswith("fk:"):
            try:
                value = int(raw) if raw != "" else None
            except ValueError:
                errors.append(f"{f['label']} must be a whole number.")
                continue
        elif kind == "float":
            try:
                value = float(raw) if raw != "" else None
            except ValueError:
                errors.append(f"{f['label']} must be a number.")
                continue
        elif kind == "choice":
            allowed = {c[0] for c in f["choices"]}
            value = raw if raw in allowed else None
        elif kind == "password":
            if raw == "":
                if existing is None:
                    errors.append("Set a password for the new user.")
                continue  # keep the current password
            if not auth.valid_password(raw):
                errors.append("Password must be at least 10 characters.")
                continue
            value = auth.hash_password(raw)
        elif kind == "blob":
            continue
        elif kind == "image":
            upload = request.files.get(name)
            if upload and upload.filename:
                value, err = save_image(upload)
                if err:
                    errors.append(err)
                    continue
            elif request.form.get(name + "__remove"):
                value = None
            else:
                continue  # keep the current image
        elif kind == "file":
            upload = request.files.get(name)
            if not upload or not upload.filename:
                continue  # keep the current file
            value, err = save_document(upload)
            if err:
                errors.append(err)
                continue
        else:
            value = raw or None
        if f["required"] and value in (None, "") and kind != "password":
            errors.append(f"{f['label']} is required.")
        data[name] = value
    names = {f["name"] for f in spec["fields"]}
    if "published" in names and g.user["role"] not in APPROVERS:
        data["published"] = existing["published"] if existing else 0
    if "slug" in names:
        base = slugify(data.get("slug") or data.get("title") or data.get("name") or "")
        data["slug"] = unique_slug(table, base, existing["id"] if existing else None)
    if table == "users" and data.get("email"):
        data["email"] = data["email"].lower()
    if table == "enquiries" and not data.get("tracking"):
        data["tracking"] = (existing or {}).get("tracking") or (
            "ONB-" + datetime.date.today().strftime("%y%m") + "-" + secrets.token_hex(3).upper())
    return data, errors


@bp.route("/t/<table>/new", methods=["GET", "POST"])
@bp.route("/t/<table>/<int:row_id>", methods=["GET", "POST"])
def edit(table, row_id=None):
    auth.require_table(table)
    spec = TABLES[table]
    row = db.get(table, row_id) if row_id else None
    if row_id and not row:
        abort(404)
    if not row_id and spec.get("no_add"):
        abort(404)
    if request.method == "POST":
        if spec.get("readonly"):
            abort(403)
        data, errors = read_form(table, spec, row)
        if table == "users" and row and row["id"] == g.user["id"] and (data.get("role") != "super_admin" or not data.get("is_active")):
            errors.append("You cannot remove your own super admin access.")
        if not errors:
            try:
                if row:
                    db.update(table, row_id, data)
                    auth.audit("update", table, row_id)
                else:
                    row_id = db.insert(table, data)
                    auth.audit("create", table, row_id)
            except Exception:
                db.conn().rollback()
                errors.append("Could not save. A record with the same unique value may already exist.")
        if not errors:
            flash("Saved.", "ok")
            return redirect(url_for("admin.rows", table=table))
        for e in errors:
            flash(e, "error")
        row = {**(row or {}), **{k: v for k, v in data.items() if k != "password_hash"}}
    if row:
        row = {k: v for k, v in row.items() if k != "data"}
    options = {f["name"]: fk_options(f["kind"]) for f in spec["fields"] if f["kind"].startswith("fk:")}
    return render_template("admin/form.html", table=table, spec=spec, row=row or {}, row_id=row_id, options=options,
                           can_publish=g.user["role"] in APPROVERS)


@bp.route("/t/<table>/<int:row_id>/delete", methods=["POST"])
def remove(table, row_id):
    auth.require_table(table)
    if TABLES[table].get("readonly"):
        abort(403)
    if table == "users" and row_id == g.user["id"]:
        flash("You cannot delete your own account.", "error")
    else:
        db.delete(table, row_id)
        auth.audit("delete", table, row_id)
        flash("Deleted.", "ok")
    return redirect(url_for("admin.rows", table=table))


@bp.route("/file/<path:name>")
def download(name):
    """Uploaded CVs and attachments are private: staff only."""
    if not (can_manage(g.user, "experts") or can_manage(g.user, "enquiries") or can_manage(g.user, "applications")):
        abort(403)
    found = storage.load(name)
    if not found:
        abort(404)
    auth.audit("download", "file")
    data, content_type = found
    return Response(data, mimetype=content_type,
                    headers={"Content-Disposition": f"attachment; filename={os.path.basename(name)}"})


@bp.route("/ai/summarise", methods=["POST"])
def ai_summarise():
    auth.require_table("funding_calls")
    summary, error = ai.summarise_call(request.form.get("text", ""))
    return {"summary": summary, "error": error}

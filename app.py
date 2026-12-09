"""Onoboddo website: public pages, forms, member accounts and the AI assistant.

Run locally:   python app.py
Run on server: gunicorn "app:create_app()"
"""
import datetime
import os
import secrets
import uuid

import markdown as md_lib
from flask import Flask, Response, abort, flash, g, jsonify, redirect, render_template, request, session, url_for
from jinja2 import pass_context
from markupsafe import Markup
from werkzeug.middleware.proxy_fix import ProxyFix

import admin
import ai
import auth
import config
import db
import i18n
import storage
from schema import (AREAS, ENQUIRY_STATUS, EXPERT_STATUS, JOB_KINDS, POST_KINDS, PROJECT_STATUS, PROJECT_TYPES, PUB_KINDS,
                    STAFF_ROLES, VISIBILITY)


def create_app():
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=config.SECRET_KEY,
        MAX_CONTENT_LENGTH=(config.MAX_UPLOAD_MB + 1) * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=config.PRODUCTION,
        PERMANENT_SESSION_LIFETIME=datetime.timedelta(days=14),
    )
    if config.PRODUCTION:
        # The host's proxy passes the visitor's address and https scheme in headers.
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    db.init_db()
    app.teardown_appcontext(db.close)
    app.register_blueprint(admin.bp)

    # ---------- helpers available to every request and template ----------

    @app.before_request
    def before():
        g.lang = session.get("lang", "en")
        g.user = None
        if request.endpoint in ("healthz", "static"):
            return
        auth.load_user()
        auth.check_csrf()

    @app.after_request
    def headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        if config.PRODUCTION:
            resp.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
        return resp

    def site_settings():
        """Settings as a dict: key -> English value, key_bn -> Bangla value, key_image -> image id."""
        if "settings" not in g:
            out = {}
            for r in db.query("SELECT key, value, value_bn, image_id FROM settings"):
                out[r["key"]] = r["value"] or ""
                out[r["key"] + "_bn"] = r["value_bn"] or ""
                out[r["key"] + "_image"] = r["image_id"]
            g.settings = out
        return g.settings

    t = i18n.t

    def say(message, category="info"):
        flash(t(message), category)

    def L(row, field):
        return i18n.pick(row, field, g.lang)

    def area_label(key):
        return t(dict(AREAS).get(key, key or ""))

    def cover(row, area=None, field="image_id"):
        """Uploaded image when there is one, otherwise the built-in illustration for the area."""
        if row and row.get(field):
            return url_for("media", media_id=row[field])
        name = area if area in ("agriculture", "technology", "disaster", "implementation", "training", "insight", "funding") else "hero"
        return url_for("static", filename=f"img/{name}.svg")

    @app.template_filter("md")
    def md_filter(text):
        # Content is written by signed-in staff in the admin panel, so it is trusted.
        return Markup(md_lib.markdown(text or "", extensions=["extra"]))

    def language_filter(func):
        # pass_context stops Jinja from pre-computing the result when the template is compiled,
        # so the visitor's language is always applied.
        @pass_context
        def wrapper(_context, value):
            return func(value)
        return wrapper

    for name, func in (("nice_date", i18n.fmt_date), ("taka", i18n.taka), ("num", i18n.num), ("digits", i18n.digits)):
        app.add_template_filter(language_filter(func), name)

    @app.context_processor
    def inject():
        settings = site_settings()
        hero = settings.get("hero_image_image")
        return {
            "t": t, "L": L, "area_label": area_label, "settings": settings, "lang": g.lang, "cover": cover,
            "hero_image": url_for("media", media_id=hero) if hero else url_for("static", filename="img/hero.svg"),
            "user": g.user, "is_staff": auth.is_staff(), "csrf_token": auth.csrf_token, "AREAS": AREAS,
            "year": datetime.date.today().year, "choice": lambda pairs, key: t(dict(pairs).get(key, key or "")),
            "PROJECT_TYPES": PROJECT_TYPES, "PROJECT_STATUS": PROJECT_STATUS, "ENQUIRY_STATUS": ENQUIRY_STATUS,
            "PUB_KINDS": PUB_KINDS, "POST_KINDS": POST_KINDS, "JOB_KINDS": JOB_KINDS, "VISIBILITY": VISIBILITY,
            "EXPERT_STATUS": EXPERT_STATUS,
        }

    def spam():
        """Hidden field trap plus a per-visitor limit on form posts."""
        return bool(request.form.get("website")) or auth.throttled("form", 20, 600)

    def save_upload(field):
        file = request.files.get(field)
        if not file or not file.filename:
            return None, None
        ext = os.path.splitext(file.filename)[1].lower()
        if ext not in config.ALLOWED_UPLOADS:
            return None, "Please upload a PDF or Word file."
        name = uuid.uuid4().hex + ext
        try:
            storage.save(file, name)
        except Exception:
            return None, "The file could not be stored. Please try again or send it by email."
        return name, None

    def form_values(*names):
        return {n: request.form.get(n, "").strip() for n in names}

    def to_int(value):
        try:
            return int(value)
        except (ValueError, TypeError):
            return None

    # ---------- main pages ----------

    @app.route("/")
    def home():
        services = db.query("SELECT * FROM services WHERE published = 1 ORDER BY sort, id LIMIT 6")
        projects = db.query("SELECT * FROM projects WHERE published = 1 ORDER BY id DESC LIMIT 3")
        posts = db.query("SELECT * FROM posts WHERE published = 1 ORDER BY published_at DESC, id DESC LIMIT 3")
        stats = db.one(
            "SELECT COUNT(*) AS projects, COUNT(DISTINCT district) AS districts, COALESCE(SUM(people_reached), 0) AS people "
            "FROM projects WHERE published = 1"
        )
        partners = db.query("SELECT * FROM partners ORDER BY sort, id LIMIT 12")
        return render_template("home.html", services=services, projects=projects, posts=posts, stats=stats, partners=partners)

    @app.route("/about")
    def about():
        page = db.by_slug("pages", "about")
        team = db.query("SELECT * FROM team WHERE published = 1 ORDER BY sort, id")
        return render_template("about.html", page=page, team=team)

    @app.route("/page/<slug>")
    def page(slug):
        row = db.by_slug("pages", slug) or abort(404)
        return render_template("page.html", page=row)

    @app.route("/faq")
    def faq():
        return render_template("faq.html", faqs=db.query("SELECT * FROM faqs ORDER BY sort, id"))

    @app.route("/lang/<code>")
    def set_lang(code):
        if code in ("en", "bn"):
            session["lang"] = code
        return redirect(request.referrer or url_for("home"))

    # ---------- services ----------

    @app.route("/services")
    def services():
        rows = db.query("SELECT * FROM services WHERE published = 1 ORDER BY sort, id")
        grouped = [(key, [r for r in rows if r["area"] == key]) for key, _ in AREAS]
        return render_template("services.html", grouped=[x for x in grouped if x[1]])

    @app.route("/services/<slug>")
    def service(slug):
        row = db.by_slug("services", slug)
        if not row or not row["published"]:
            abort(404)
        related = db.query("SELECT * FROM projects WHERE published = 1 AND sector = %s ORDER BY id DESC LIMIT 3", [row["area"]])
        return render_template("service.html", s=row, related=related)

    @app.route("/service-finder", methods=["GET", "POST"])
    def finder():
        results, need, area = None, "", ""
        if request.method == "POST":
            need, area = request.form.get("need", "").strip()[:500], request.form.get("area", "")
            hits = ai.retrieve(need, limit=6, only={"services"}, lang=g.lang)
            results = [h["row"] for h in hits if not area or h["row"]["area"] == area]
            if not results and area:
                results = db.query("SELECT * FROM services WHERE published = 1 AND area = %s ORDER BY sort", [area])
        return render_template("finder.html", results=results, need=need, area=area)

    # ---------- projects ----------

    @app.route("/projects")
    def projects():
        where, params = ["published = 1"], []
        filters = {k: request.args.get(k, "") for k in ("type", "status", "sector", "district")}
        for key, value in filters.items():
            if value:
                where.append(f"{key} = %s")
                params.append(value)
        rows = db.query(f"SELECT * FROM projects WHERE {' AND '.join(where)} ORDER BY id DESC", params)
        districts = db.query(
            "SELECT DISTINCT district, district_bn FROM projects WHERE published = 1 AND district IS NOT NULL ORDER BY district")
        pins = [{"title": L(r, "title"), "lat": r["lat"], "lng": r["lng"], "url": url_for("project", slug=r["slug"]),
                 "district": L(r, "district")} for r in rows if r["lat"] and r["lng"]]
        return render_template("projects.html", projects=rows, filters=filters, districts=districts, pins=pins)

    @app.route("/projects/<slug>")
    def project(slug):
        row = db.by_slug("projects", slug)
        if not row or not row["published"]:
            abort(404)
        updates = db.query("SELECT * FROM project_updates WHERE project_id = %s ORDER BY id DESC", [row["id"]])
        return render_template("project.html", p=row, updates=updates)

    # ---------- research ----------

    @app.route("/research")
    def research():
        term, theme = request.args.get("q", "").strip(), request.args.get("theme", "")
        where, params = ["published = 1"], []
        if theme:
            where.append("theme = %s")
            params.append(theme)
        if term:
            where.append("(LOWER(title) LIKE %s OR LOWER(COALESCE(abstract, '')) LIKE %s OR LOWER(COALESCE(authors, '')) LIKE %s)")
            params += [f"%{term.lower()}%"] * 3
        rows = db.query(f"SELECT * FROM publications WHERE {' AND '.join(where)} ORDER BY year DESC, id DESC", params)
        return render_template("research.html", pubs=rows, term=term, theme=theme)

    @app.route("/research/<slug>")
    def publication(slug):
        row = db.by_slug("publications", slug)
        if not row or not row["published"]:
            abort(404)
        return render_template("publication.html", pub=row)

    @app.route("/research/<slug>/download")
    def publication_download(slug):
        row = db.by_slug("publications", slug)
        if not row or not row["published"] or not row["file_url"]:
            abort(404)
        db.execute("UPDATE publications SET downloads = COALESCE(downloads, 0) + 1 WHERE id = %s", [row["id"]])
        return redirect(row["file_url"])

    # ---------- funding ----------

    def visible_levels():
        if auth.is_staff():
            return ["public", "members", "staff"]
        return ["public", "members"] if g.user else ["public"]

    @app.route("/funding")
    def funding():
        levels = visible_levels()
        marks = ", ".join(["%s"] * len(levels))
        sector = request.args.get("sector", "")
        where, params = [f"visibility IN ({marks})", "(deadline IS NULL OR deadline >= %s)"], levels + [db.today()]
        if sector:
            where.append("sector = %s")
            params.append(sector)
        calls = db.query(f"SELECT * FROM funding_calls WHERE {' AND '.join(where)} ORDER BY deadline", params)
        hidden = 0 if g.user else db.scalar(
            "SELECT COUNT(*) AS n FROM funding_calls WHERE visibility = 'members' AND (deadline IS NULL OR deadline >= %s)", [db.today()])
        campaigns = db.query("SELECT * FROM campaigns WHERE published = 1 AND status = 'open' ORDER BY id DESC")
        partners = db.query("SELECT * FROM partners ORDER BY sort, id")
        return render_template("funding.html", calls=calls, hidden=hidden, campaigns=campaigns, partners=partners, sector=sector)

    @app.route("/funding/campaign/<slug>", methods=["GET", "POST"])
    def campaign(slug):
        row = db.by_slug("campaigns", slug)
        if not row or not row["published"]:
            abort(404)
        if request.method == "POST":
            v = form_values("name", "email", "phone", "amount", "message")
            if spam():
                pass
            elif not v["name"] or not v["email"]:
                say("Please give your name and email.", "error")
                return render_template("campaign.html", c=row, v=v)
            else:
                db.insert("pledges", {"campaign_id": row["id"], "name": v["name"], "email": v["email"].lower(), "phone": v["phone"],
                                      "amount": to_int(v["amount"]), "message": v["message"]})
            say("Thank you. We have recorded your pledge and will contact you. No payment has been taken.", "ok")
            return redirect(url_for("campaign", slug=slug))
        return render_template("campaign.html", c=row, v={})

    # ---------- insights, events, careers ----------

    @app.route("/insights")
    def insights():
        kind = request.args.get("kind", "")
        where, params = ["published = 1"], []
        if kind in ("insight", "news"):
            where.append("kind = %s")
            params.append(kind)
        rows = db.query(f"SELECT * FROM posts WHERE {' AND '.join(where)} ORDER BY published_at DESC, id DESC", params)
        return render_template("insights.html", posts=rows, kind=kind)

    @app.route("/insights/<slug>")
    def post(slug):
        row = db.by_slug("posts", slug)
        if not row or not row["published"]:
            abort(404)
        return render_template("post.html", post=row)

    @app.route("/events")
    def events():
        rows = db.query("SELECT * FROM events WHERE published = 1 ORDER BY date DESC")
        return render_template("events.html", events=rows, today=db.today())

    @app.route("/events/<slug>", methods=["GET", "POST"])
    def event(slug):
        row = db.by_slug("events", slug)
        if not row or not row["published"]:
            abort(404)
        if request.method == "POST":
            v = form_values("name", "email", "phone", "organisation")
            if not spam():
                if not v["name"] or not v["email"]:
                    say("Please give your name and email.", "error")
                    return render_template("event.html", e=row, v=v, today=db.today())
                db.insert("registrations", {"event_id": row["id"], **v, "email": v["email"].lower()})
            say("You are registered. We will email the details.", "ok")
            return redirect(url_for("event", slug=slug))
        return render_template("event.html", e=row, v={}, today=db.today())

    @app.route("/careers")
    def careers():
        rows = db.query("SELECT * FROM jobs WHERE published = 1 ORDER BY deadline DESC")
        return render_template("careers.html", jobs=rows, today=db.today())

    @app.route("/careers/<slug>", methods=["GET", "POST"])
    def job(slug):
        row = db.by_slug("jobs", slug)
        if not row or not row["published"]:
            abort(404)
        if request.method == "POST":
            v = form_values("name", "email", "phone", "cover")
            if not spam():
                cv, err = save_upload("cv")
                if not v["name"] or not v["email"] or err:
                    say(err or "Please give your name and email.", "error")
                    return render_template("job.html", j=row, v=v, today=db.today())
                db.insert("applications", {"job_id": row["id"], **v, "email": v["email"].lower(), "cv_path": cv})
            say("Application received. Thank you.", "ok")
            return redirect(url_for("job", slug=slug))
        return render_template("job.html", j=row, v={}, today=db.today())

    # ---------- forms: roster, proposal, contact, newsletter ----------

    @app.route("/experts/join", methods=["GET", "POST"])
    def roster():
        v = {}
        if request.method == "POST":
            v = form_values("name", "email", "phone", "sector", "district", "years", "daily_rate", "skills")
            if not spam():
                cv, err = save_upload("cv")
                if not v["name"] or not v["email"] or not request.form.get("consent") or err:
                    say(err or "Name, email and consent are required.", "error")
                    return render_template("roster.html", v=v)
                db.insert("experts", {
                    "name": v["name"], "email": v["email"].lower(), "phone": v["phone"],
                    "sector": v["sector"] if v["sector"] in dict(AREAS) else None, "district": v["district"],
                    "years": to_int(v["years"]), "daily_rate": to_int(v["daily_rate"]), "skills": v["skills"],
                    "cv_path": cv, "status": "new",
                })
            say("Thank you. Your profile is in our roster for review.", "ok")
            return redirect(url_for("roster"))
        return render_template("roster.html", v=v)

    def new_tracking():
        return "ONB-" + datetime.date.today().strftime("%y%m") + "-" + secrets.token_hex(3).upper()

    def save_enquiry(kind, v, file_name=None):
        tracking = new_tracking()
        db.insert("enquiries", {
            "tracking": tracking, "kind": kind, "name": v.get("name"), "organisation": v.get("organisation"),
            "email": (v.get("email") or "").lower(), "phone": v.get("phone"),
            "service_area": v.get("service_area") if v.get("service_area") in dict(AREAS) else None,
            "district": v.get("district"), "budget": v.get("budget"), "deadline": v.get("deadline") or None,
            "message": v.get("message"), "file_path": file_name, "status": "new",
        })
        return tracking

    @app.route("/request-proposal", methods=["GET", "POST"])
    def proposal():
        v = {"service_area": request.args.get("area", "")}
        if request.method == "POST":
            v = form_values("name", "organisation", "email", "phone", "service_area", "district", "budget", "deadline", "message")
            if spam():
                return redirect(url_for("home"))
            attachment, err = save_upload("attachment")
            if not v["name"] or not v["email"] or not v["message"] or not request.form.get("consent") or err:
                say(err or "Name, email, a short description and consent are required.", "error")
                return render_template("proposal.html", v=v)
            tracking = save_enquiry("proposal", v, attachment)
            return render_template("proposal_done.html", tracking=tracking, email=v["email"])
        return render_template("proposal.html", v=v)

    @app.route("/track")
    def track():
        number, email = request.args.get("no", "").strip().upper(), request.args.get("email", "").strip().lower()
        row = None
        if number and email and not auth.throttled("track", 20, 600):
            row = db.one("SELECT tracking, kind, status, created_at, service_area FROM enquiries WHERE tracking = %s AND email = %s",
                         [number, email])
        return render_template("track.html", row=row, number=number, email=email, searched=bool(number and email))

    @app.route("/contact", methods=["GET", "POST"])
    def contact():
        v = {}
        if request.method == "POST":
            v = form_values("name", "organisation", "email", "phone", "message")
            kind = "partner" if request.form.get("kind") == "partner" else "contact"
            if not spam():
                if not v["name"] or not v["email"] or not v["message"]:
                    say("Name, email and message are required.", "error")
                    return render_template("contact.html", v=v)
                save_enquiry(kind, v)
            say("Message received. We will reply soon.", "ok")
            return redirect(url_for("contact"))
        return render_template("contact.html", v=v)

    @app.route("/subscribe", methods=["POST"])
    def subscribe():
        email = request.form.get("email", "").strip().lower()
        if "@" in email and not spam():
            if not db.one("SELECT id FROM subscribers WHERE email = %s", [email]):
                db.insert("subscribers", {"email": email})
            say("Subscribed. Thank you.", "ok")
        else:
            say("Please enter a valid email.", "error")
        return redirect(request.referrer or url_for("home"))

    # ---------- search and AI ----------

    @app.route("/search")
    def search():
        term = request.args.get("q", "").strip()[:200]
        return render_template("search.html", term=term, hits=ai.retrieve(term, limit=20, lang=g.lang) if term else [])

    @app.route("/api/assistant", methods=["POST"])
    def assistant():
        data = request.get_json(silent=True) or {}
        question = str(data.get("question", "")).strip()
        if not question:
            return jsonify({"answer": t("Please type a question."), "sources": [], "mode": "none"})
        sid = session.setdefault("chat_id", uuid.uuid4().hex)
        used = db.scalar("SELECT COUNT(*) AS n FROM chat_log WHERE session = %s AND created_at >= %s", [sid, db.today()])
        if used >= ai.DAILY_LIMIT or auth.throttled("chat", 30, 600):
            return jsonify({"answer": t("You have reached the daily limit for the assistant. Please use the contact page."),
                            "sources": [], "mode": "limit"})
        result = ai.answer(question, g.lang)
        db.insert("chat_log", {"session": sid, "question": question[:500], "answer": result["answer"][:2000], "mode": result["mode"]})
        return jsonify(result)

    # ---------- accounts ----------

    @app.route("/signup", methods=["GET", "POST"])
    def signup():
        v = {}
        if request.method == "POST":
            v = form_values("name", "email")
            password = request.form.get("password", "")
            email = v["email"].lower()
            if spam():
                return redirect(url_for("home"))
            if not v["name"] or "@" not in email or not auth.valid_password(password):
                say("Give your name, a valid email and a password of at least 10 characters.", "error")
            elif db.one("SELECT id FROM users WHERE email = %s", [email]):
                say("This email already has an account. Please sign in.", "error")
            else:
                uid = db.insert("users", {"email": email, "name": v["name"], "role": "member", "is_active": 1,
                                          "password_hash": auth.hash_password(password)})
                auth.sign_in({"id": uid})
                say("Welcome to Onoboddo.", "ok")
                return redirect(url_for("account"))
        return render_template("signup.html", v=v)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            if auth.throttled("login", 8, 600):
                say("Too many attempts. Please wait ten minutes.", "error")
            else:
                user = auth.authenticate(request.form.get("email", ""), request.form.get("password", ""))
                if user:
                    auth.sign_in(user)
                    target = request.form.get("next", "")
                    if not target.startswith("/") or target.startswith("//"):
                        target = url_for("admin.dashboard") if user["role"] in STAFF_ROLES else url_for("account")
                    return redirect(target)
                say("Email or password is not correct.", "error")
        return render_template("login.html", next=request.args.get("next", ""))

    @app.route("/logout", methods=["POST"])
    def logout():
        session.clear()
        return redirect(url_for("home"))

    @app.route("/account")
    @auth.login_required
    def account():
        email = g.user["email"]
        return render_template(
            "account.html",
            enquiries=db.query("SELECT * FROM enquiries WHERE email = %s ORDER BY id DESC", [email]),
            expert=db.one("SELECT * FROM experts WHERE email = %s ORDER BY id DESC", [email]),
            registrations=db.query(
                "SELECT e.title, e.title_bn, e.date, e.slug FROM registrations r JOIN events e ON e.id = r.event_id WHERE r.email = %s ORDER BY r.id DESC",
                [email]),
            pledges=db.query(
                "SELECT c.title, c.title_bn, c.slug, p.amount FROM pledges p JOIN campaigns c ON c.id = p.campaign_id WHERE p.email = %s ORDER BY p.id DESC",
                [email]),
        )

    # ---------- system ----------

    @app.route("/media/<int:media_id>")
    def media(media_id):
        row = db.one("SELECT content_type, data FROM media WHERE id = %s", [media_id])
        if not row or not row["data"]:
            abort(404)
        resp = Response(bytes(row["data"]), mimetype=row["content_type"] or "application/octet-stream")
        resp.headers["Cache-Control"] = "public, max-age=86400"
        return resp

    @app.route("/healthz")
    def healthz():
        """Cheap check for the host and uptime monitors. It does not touch the database,
        so frequent pings do not keep a serverless database (Neon) running all month."""
        return "ok"

    @app.route("/healthz/db")
    def healthz_db():
        """Full check: confirms the database answers. Open it once after deploying."""
        tables = db.scalar("SELECT COUNT(*) AS n FROM services")
        return f"ok: database connected ({'PostgreSQL' if db.IS_PG else 'SQLite'}), {tables} services"

    @app.route("/robots.txt")
    def robots():
        lines = ["User-agent: *", "Disallow: /admin/", "Disallow: /account", "Disallow: /api/",
                 f"Sitemap: {request.url_root.rstrip('/')}/sitemap.xml"]
        return Response("\n".join(lines) + "\n", mimetype="text/plain")

    @app.route("/sitemap.xml")
    def sitemap():
        root = request.url_root.rstrip("/")
        urls = ["/", "/about", "/services", "/projects", "/research", "/funding", "/insights", "/events", "/careers",
                "/faq", "/contact", "/request-proposal", "/experts/join"]
        for table, prefix in (("services", "/services/"), ("projects", "/projects/"), ("posts", "/insights/"),
                              ("publications", "/research/"), ("events", "/events/"), ("jobs", "/careers/")):
            urls += [prefix + r["slug"] for r in db.query(f"SELECT slug FROM {table} WHERE published = 1")]
        body = "".join(f"<url><loc>{root}{u}</loc></url>" for u in urls)
        return Response(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>',
                        mimetype="application/xml")

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(413)
    @app.errorhandler(500)
    def error(exc):
        code = getattr(exc, "code", 500) or 500
        messages = {400: "The form could not be accepted. Please reload and try again.", 403: "You do not have access to this page.",
                    404: "This page does not exist.", 413: "The file is too large.",
                    500: "Something went wrong on our side."}
        try:
            return render_template("error.html", code=code, message=t(messages.get(code, "Error"))), code
        except Exception:
            return messages.get(code, "Error"), code

    return app


if __name__ == "__main__":
    create_app().run(debug=not config.PRODUCTION, port=int(os.environ.get("PORT", "5000")))

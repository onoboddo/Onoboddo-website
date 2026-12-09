"""End-to-end checks with Flask's test client on a throwaway SQLite database.

    python tests/test_site.py
"""
import html as html_lib
import io
import os
import re
import sys
import tempfile

TMP = tempfile.mkdtemp()
os.environ.pop("DATABASE_URL", None)
os.environ["SQLITE_PATH"] = os.path.join(TMP, "test.sqlite3")
os.environ["ADMIN_EMAIL"] = "boss@example.org"
os.environ["ADMIN_PASSWORD"] = "super-secret-pass"
os.environ["SECRET_KEY"] = "test-key"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import seed  # noqa: E402
from app import create_app  # noqa: E402
from schema import TABLES  # noqa: E402

seed.seed()
app = create_app()
checks = 0


def ok(cond, label):
    global checks
    checks += 1
    if not cond:
        raise AssertionError(label)


def token(client, path="/"):
    html = client.get(path).get_data(as_text=True)
    return re.search(r'name="csrf-token" content="([^"]+)"', html).group(1)


def post(client, path, data=None, **kw):
    data = dict(data or {})
    data["_csrf"] = token(client)
    return client.post(path, data=data, **kw)


PNG = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
       b"\x00\x00\x00\rIDATx\x9cc\xf8\xcf\xc0\x00\x00\x03\x01\x01\x00\xc9\xfe\x92\xef\x00\x00\x00\x00IEND\xaeB`\x82")
ALLOWED_LATIN = {"whatsapp", "facebook", "linkedin", "youtube", "onb", "example", "org", "you", "pdf"}


def visible_text(html):
    html = re.sub(r"<(script|style)\b.*?</\1>", " ", html, flags=re.S)
    html = re.sub(r'<div class="lang-toggle".*?</div>', " ", html, flags=re.S)
    html = re.sub(r"<[^>]+>", " ", html)
    return html_lib.unescape(html)


def all_text_keys():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    keys = set()
    pat = re.compile(r"""(?<![\w.])(?:t|say|i18n\.t)\(\s*(?:err or )?(?:'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)")""")
    files = [os.path.join(root, "templates", f) for f in os.listdir(os.path.join(root, "templates")) if f.endswith(".html")]
    files += [os.path.join(root, f) for f in ("app.py", "auth.py", "ai.py")]
    for path in files:
        for a, b in pat.findall(open(path, encoding="utf-8").read()):
            keys.add(a or b)
    return keys


def bilingual(a, c):
    """Everything in Bangla in Bangla mode, everything in English in English mode, and staff can change all of it."""
    import i18n
    import schema

    missing = sorted(k for k in all_text_keys() if k not in i18n.BN)
    ok(not missing, f"interface texts without Bangla: {missing}")
    for group in (schema.AREAS, schema.PROJECT_TYPES, schema.PROJECT_STATUS, schema.ENQUIRY_STATUS, schema.VISIBILITY,
                  schema.PUB_KINDS, schema.POST_KINDS, schema.JOB_KINDS, schema.EXPERT_STATUS):
        for _, label in group:
            ok(label in i18n.BN, f"choice label without Bangla: {label}")

    v = app.test_client()
    paths = ["/", "/about", "/services", "/service-finder", "/projects", "/research", "/funding", "/insights", "/events", "/careers",
             "/experts/join", "/request-proposal", "/track", "/contact", "/faq", "/page/privacy", "/page/terms", "/page/safeguarding",
             "/page/complaints", "/login", "/signup", "/search?q=সেচ", "/nope"]
    for listing, pattern in [("/services", r'href="(/services/[a-z0-9-]+)"'), ("/projects", r'href="(/projects/[a-z0-9-]+)"'),
                             ("/research", r'href="(/research/[a-z0-9-]+)"'), ("/funding", r'href="(/funding/campaign/[a-z0-9-]+)"'),
                             ("/insights", r'href="(/insights/[a-z0-9-]+)"'), ("/events", r'href="(/events/[a-z0-9-]+)"'),
                             ("/careers", r'href="(/careers/[a-z0-9-]+)"')]:
        paths += sorted(set(re.findall(pattern, v.get(listing).get_data(as_text=True))))
    # English mode: no Bangla letters outside the toggle
    for path in paths:
        text = visible_text(v.get(path).get_data(as_text=True))
        found = re.findall(r"[\u0980-\u09FF]+", text)
        ok(not found or path.startswith("/search"), f"Bangla text in English mode on {path}: {found[:5]}")
    # Bangla mode: no English words
    v.get("/lang/bn")
    for path in paths:
        text = visible_text(v.get(path).get_data(as_text=True))
        words = [w for w in re.findall(r"[A-Za-z]{2,}", text) if w.lower() not in ALLOWED_LATIN]
        ok(not words, f"English words in Bangla mode on {path}: {sorted(set(words))[:12]}")
        ok(not re.search(r"[0-9]", re.sub(r"ONB-\S+", "", text)), f"Latin digits in Bangla mode on {path}: {re.findall(r'[^ ]*[0-9][^ ]*', text)[:6]}")
    r = v.post("/api/assistant", json={"question": "সেচ ব্যবস্থার নকশা করেন?"}, headers={"X-CSRF-Token": token(v)}).get_json()
    ok(r["sources"] and re.search(r"[\u0980-\u09FF]", r["answer"]) and not re.search(r"[A-Za-z]{3,}", r["answer"]), "assistant answers in Bangla")
    r = post(v, "/contact", {"name": "", "email": "", "message": ""})
    ok("নাম, ইমেইল ও বার্তা আবশ্যক" in r.get_data(as_text=True), "form messages in Bangla")

    # --- admin: images ---
    r = post(a, "/admin/t/services/new", {"title": "Seed testing", "title_bn": "বীজ পরীক্ষা", "area": "agriculture", "summary": "Seed quality tests.",
                                          "summary_bn": "বীজের মান পরীক্ষা।", "published": "1", "image_id": (io.BytesIO(PNG), "seed.png")},
             content_type="multipart/form-data", follow_redirects=True)
    ok(b"Saved" in r.data, "admin creates a service with an image")
    page = c.get("/services/seed-testing").get_data(as_text=True)
    media_url = re.search(r'src="(/media/\d+)"', page)
    ok(media_url, "uploaded image is used on the public page")
    img = c.get(media_url.group(1))
    ok(img.status_code == 200 and img.mimetype == "image/png" and img.data == PNG, "image is served from the database")
    ok("বীজ পরীক্ষা" in v.get("/services/seed-testing").get_data(as_text=True), "Bangla content entered by admin shows in Bangla mode")
    r = post(a, "/admin/t/services/new", {"title": "Bad image", "area": "agriculture", "image_id": (io.BytesIO(b"<script>"), "x.png")},
             content_type="multipart/form-data")
    ok(b"not a valid image" in r.data, "fake image refused")
    r = post(a, "/admin/t/services/new", {"title": "Bad type", "area": "agriculture", "image_id": (io.BytesIO(b"x"), "x.svg")},
             content_type="multipart/form-data")
    ok(b"JPG, PNG, WebP or GIF" in r.data, "image type limited")
    ok("seed.png" in a.get("/admin/t/media").get_data(as_text=True), "image library lists the upload")
    sid = re.search(r"/admin/t/services/(\d+)", a.get("/admin/t/services?q=seed").get_data(as_text=True)).group(1)
    post(a, f"/admin/t/services/{sid}", {"title": "Seed testing", "area": "agriculture", "slug": "seed-testing", "published": "1", "image_id__remove": "1"})
    ok("/static/img/agriculture.svg" in c.get("/services/seed-testing").get_data(as_text=True), "removing the image falls back to the illustration")
    ok("/static/img/hero.svg" in c.get("/").get_data(as_text=True), "home page uses the built-in picture by default")
    ok(c.get("/static/img/hero.svg").status_code == 200, "illustrations are served")

    # --- admin: settings, interface text, files, manual entries ---
    row = re.search(r"/admin/t/settings/(\d+)", a.get("/admin/t/settings?q=tagline").get_data(as_text=True)).group(1)
    post(a, f"/admin/t/settings/{row}", {"key": "tagline", "label": "Home page headline", "value": "Advice that gets built.", "value_bn": "যে পরামর্শ বাস্তবে রূপ নেয়।"})
    ok("Advice that gets built." in c.get("/").get_data(as_text=True), "admin changes the English headline")
    ok("যে পরামর্শ বাস্তবে রূপ নেয়।" in v.get("/").get_data(as_text=True), "admin changes the Bangla headline")
    hero = re.search(r"/admin/t/settings/(\d+)", a.get("/admin/t/settings?q=hero_image").get_data(as_text=True)).group(1)
    post(a, f"/admin/t/settings/{hero}", {"key": "hero_image", "label": "Home page picture", "image_id": (io.BytesIO(PNG), "hero.png")},
         content_type="multipart/form-data")
    ok(re.search(r'<div class="hero-art">\s*<img src="/media/\d+"', c.get("/").get_data(as_text=True)), "admin replaces the home page picture")
    row = re.search(r"/admin/t/texts/(\d+)", a.get("/admin/t/texts?q=Featured+projects").get_data(as_text=True)).group(1)
    post(a, f"/admin/t/texts/{row}", {"key": "Featured projects", "en": "Our recent work", "bn": "আমাদের সাম্প্রতিক কাজ"})
    ok("Our recent work" in c.get("/").get_data(as_text=True) and "আমাদের সাম্প্রতিক কাজ" in v.get("/").get_data(as_text=True),
       "admin changes interface text in both languages")
    r = post(a, "/admin/t/experts/new", {"name": "Entered by admin", "sector": "technology", "status": "vetted",
                                         "cv_path": (io.BytesIO(b"%PDF admin"), "cv.pdf")}, content_type="multipart/form-data", follow_redirects=True)
    ok(b"Saved" in r.data, "admin adds an expert with a CV")
    eid = re.search(r"/admin/t/experts/(\d+)", a.get("/admin/t/experts?q=Entered").get_data(as_text=True)).group(1)
    link = re.search(r'href="(/admin/file/[^"]+)"', a.get(f"/admin/t/experts/{eid}").get_data(as_text=True)).group(1)
    ok(a.get(link).data == b"%PDF admin", "CV uploaded by admin can be downloaded")
    r = post(a, "/admin/t/enquiries/new", {"name": "Phone enquiry", "kind": "contact", "status": "new", "email": "p@example.org"}, follow_redirects=True)
    ok(re.search(rb"ONB-\d{4}-[0-9A-F]{6}</a></td>\s*<td>\s*Phone enquiry", r.data) or b"Phone enquiry" in r.data, "admin adds an enquiry by hand")
    ok(re.search(r"ONB-\d{4}-[0-9A-F]{6}", a.get("/admin/t/enquiries?q=Phone+enquiry").get_data(as_text=True)), "tracking number created automatically")
    for table, data in [("projects", {"title": "Admin project", "title_bn": "অ্যাডমিন প্রকল্প", "type": "own", "status": "ongoing", "published": "1"}),
                        ("publications", {"title": "Admin paper", "published": "1"}), ("funding_calls", {"title": "Admin call", "visibility": "public"}),
                        ("campaigns", {"title": "Admin campaign", "status": "open", "published": "1"}), ("partners", {"name": "Admin partner"}),
                        ("posts", {"title": "Admin post", "kind": "news", "published": "1"}), ("events", {"title": "Admin event", "published": "1"}),
                        ("jobs", {"title": "Admin job", "published": "1"}), ("team", {"name": "Admin person", "published": "1"}),
                        ("faqs", {"question": "Admin question?", "answer": "Yes."}), ("pages", {"title": "Admin page", "slug": "admin-page"}),
                        ("subscribers", {"email": "s@example.org"}), ("settings", {"key": "extra", "value": "x"}),
                        ("texts", {"key": "Extra text", "en": "Extra", "bn": "অতিরিক্ত"})]:
        r = post(a, f"/admin/t/{table}/new", data, follow_redirects=True)
        ok(b"Saved" in r.data, f"admin can add to {table}")
    ok(c.get("/projects/admin-project").status_code == 200 and c.get("/page/admin-page").status_code == 200, "admin entries are live")


def run():
    c = app.test_client()

    # --- every public page renders ---
    pages = ["/", "/about", "/services", "/service-finder", "/projects", "/research", "/funding", "/insights", "/events",
             "/careers", "/experts/join", "/request-proposal", "/track", "/contact", "/faq", "/page/privacy", "/page/terms",
             "/search?q=irrigation", "/login", "/signup", "/healthz", "/projects?status=ongoing&sector=agriculture",
             "/research?q=water&theme=agriculture", "/insights?kind=insight", "/funding?sector=agriculture"]
    html = c.get("/services").get_data(as_text=True)
    pages += sorted(set(re.findall(r'href="(/services/[a-z0-9-]+)"', html)))
    for listing, pattern in [("/projects", r'href="(/projects/[a-z0-9-]+)"'), ("/research", r'href="(/research/[a-z0-9-]+)"'),
                             ("/funding", r'href="(/funding/campaign/[a-z0-9-]+)"'), ("/insights", r'href="(/insights/[a-z0-9-]+)"'),
                             ("/events", r'href="(/events/[a-z0-9-]+)"'), ("/careers", r'href="(/careers/[a-z0-9-]+)"')]:
        found = sorted(set(re.findall(pattern, c.get(listing).get_data(as_text=True))))
        ok(found, f"detail links on {listing}")
        pages += found
    for p in pages:
        r = c.get(p)
        ok(r.status_code == 200, f"GET {p} -> {r.status_code}")
    ok(len([p for p in pages if p.startswith("/services/")]) == 9, "nine service pages")
    ok(c.get("/nope").status_code == 404, "404 page")
    ok("X-Content-Type-Options" in c.get("/").headers, "security headers")
    ok("database connected" in c.get("/healthz/db").get_data(as_text=True), "database health check")
    ok("Disallow: /admin/" in c.get("/robots.txt").get_data(as_text=True), "robots.txt")
    ok("/services/irrigation-and-water-management</loc>" in c.get("/sitemap.xml").get_data(as_text=True), "sitemap lists pages")
    ok(c.get("/static/img/favicon.svg").status_code == 200, "favicon")

    # --- language switch ---
    c.get("/lang/bn")
    home = c.get("/").get_data(as_text=True)
    ok("সেবা" in home and "কৃষি" in home and "অনবদ্য" in home, "Bangla interface and content")
    ok("১,২৬০" in home, "Bangla digits in numbers")
    ok('class="lang-toggle"' in home and 'href="/lang/en"' in home, "language toggle on the page")
    c.get("/lang/en")

    # --- CSRF ---
    ok(c.post("/contact", data={"name": "x"}).status_code == 400, "POST without CSRF token is refused")

    # --- proposal with upload, then tracking ---
    r = post(c, "/request-proposal", {"name": "Rina", "organisation": "Test NGO", "email": "rina@example.org", "service_area": "disaster",
                                      "message": "We need a flood early warning plan.", "consent": "1",
                                      "attachment": (io.BytesIO(b"%PDF-1.4 test"), "tor.pdf")}, content_type="multipart/form-data")
    body = r.get_data(as_text=True)
    m = re.search(r"ONB-\d{4}-[0-9A-F]{6}", body)
    ok(r.status_code == 200 and m, "proposal accepted with tracking number")
    tracking = m.group(0)
    t = c.get(f"/track?no={tracking}&email=rina@example.org").get_data(as_text=True)
    ok("New" in t and tracking in t, "tracking page shows status")
    ok("No request found" in c.get(f"/track?no={tracking}&email=other@example.org").get_data(as_text=True), "tracking needs the right email")
    r = post(c, "/request-proposal", {"name": "A", "email": "a@example.org", "message": "x", "consent": "1",
                                      "attachment": (io.BytesIO(b"MZ"), "virus.exe")}, content_type="multipart/form-data")
    ok("PDF or Word" in r.get_data(as_text=True), "unsafe upload type refused")
    r = post(c, "/request-proposal", {"name": "A", "email": "a@example.org"})
    ok("required" in r.get_data(as_text=True), "proposal validation")

    # --- other forms ---
    ok(post(c, "/contact", {"name": "Karim", "email": "k@example.org", "message": "Hello", "kind": "partner"}, follow_redirects=True).status_code == 200, "contact")
    ok(b"Subscribed" in post(c, "/subscribe", {"email": "news@example.org"}, follow_redirects=True).data, "subscribe")
    r = post(c, "/experts/join", {"name": "Dr Expert", "email": "rina@example.org", "sector": "agriculture", "years": "12", "daily_rate": "15000",
                                  "skills": "Irrigation design", "consent": "1", "cv": (io.BytesIO(b"%PDF cv"), "cv.pdf")},
             content_type="multipart/form-data", follow_redirects=True)
    ok(b"roster for review" in r.data, "roster application")
    event = [p for p in pages if p.startswith("/events/")][0]
    ok(b"You are registered" in post(c, event, {"name": "Rina", "email": "rina@example.org"}, follow_redirects=True).data, "event registration")
    job = [p for p in pages if p.startswith("/careers/")][0]
    r = post(c, job, {"name": "Apu", "email": "apu@example.org", "cv": (io.BytesIO(b"%PDF cv"), "apu.pdf")},
             content_type="multipart/form-data", follow_redirects=True)
    ok(b"Application received" in r.data, "job application")
    camp = [p for p in pages if p.startswith("/funding/campaign/")][0]
    ok(b"No payment has been taken" in post(c, camp, {"name": "Rina", "email": "rina@example.org", "amount": "5000"}, follow_redirects=True).data, "pledge")
    r = post(c, "/service-finder", {"need": "flood early warning for our villages", "area": ""})
    ok(b"Early warning" in r.data, "service finder matches by meaning words")

    # --- honeypot: bots are ignored silently ---
    before = app.test_client()
    post(before, "/contact", {"name": "Bot", "email": "b@example.org", "message": "spam", "website": "http://spam"})

    # --- AI assistant (no API key: search mode) ---
    r = c.post("/api/assistant", json={"question": "Do you design solar irrigation?"}, headers={"X-CSRF-Token": token(c)})
    data = r.get_json()
    ok(r.status_code == 200 and data["mode"] == "search" and data["sources"], "assistant answers from site content")
    r = c.post("/api/assistant", json={"question": "zzzz qqqq"}, headers={"X-CSRF-Token": token(c)})
    ok(r.get_json()["mode"] == "none", "assistant says when it does not know")
    ok(c.post("/api/assistant", json={"question": "hi"}).status_code == 400, "assistant needs CSRF token")

    # --- members ---
    ok(c.get("/funding").get_data(as_text=True).count("[Sample]") >= 1, "public sees public calls")
    ok("Anticipatory" not in c.get("/funding").get_data(as_text=True), "members-only call hidden from public")
    r = post(c, "/signup", {"name": "Rina", "email": "rina@example.org", "password": "long-enough-pass"}, follow_redirects=True)
    ok(b"My requests" in r.data and tracking.encode() in r.data, "signup then dashboard shows own request")
    ok("Anticipatory" in c.get("/funding").get_data(as_text=True), "member sees members-only call")
    ok(c.get("/admin/").status_code == 403, "member cannot open admin")
    ok(post(c, "/signup", {"name": "X", "email": "x@example.org", "password": "short"}).data.count(b"at least 10") >= 1, "weak password refused")

    anon = app.test_client()
    ok(anon.get("/admin/").status_code == 302, "anonymous is sent to sign-in")
    ok(anon.get("/account").status_code == 302, "account needs sign-in")

    # --- super admin ---
    a = app.test_client()
    ok(b"not correct" in post(a, "/login", {"email": "boss@example.org", "password": "wrong"}).data, "wrong password refused")
    r = post(a, "/login", {"email": "boss@example.org", "password": "super-secret-pass"})
    ok(r.status_code == 302 and "/admin" in r.headers["Location"], "super admin signs in")
    dash = a.get("/admin/").get_data(as_text=True)
    ok(tracking in dash and "Funding deadlines" in dash, "dashboard shows enquiries and deadlines")
    for table in TABLES:
        ok(a.get(f"/admin/t/{table}").status_code == 200, f"admin list {table}")
        expected = 404 if TABLES[table].get("no_add") else 200
        ok(a.get(f"/admin/t/{table}/new").status_code == expected, f"admin form {table}")
    ok("Bot" not in a.get("/admin/t/enquiries").get_data(as_text=True), "honeypot submission was dropped")
    r = post(a, "/admin/t/services/new", {"title": "Soil testing", "area": "agriculture", "summary": "Lab and field soil tests.", "published": "1"}, follow_redirects=True)
    ok(b"Saved" in r.data and b"Soil testing" in r.data, "admin creates a service")
    ok(c.get("/services/soil-testing").status_code == 200, "new service is live")
    row_id = re.search(r"/admin/t/services/(\d+)\"[^>]*>Edit</a>", a.get("/admin/t/services?q=soil").get_data(as_text=True)).group(1)
    r = post(a, f"/admin/t/services/{row_id}", {"title": "Soil and water testing", "area": "agriculture", "slug": "soil-testing", "published": "1"}, follow_redirects=True)
    ok(b"Soil and water testing" in r.data, "admin edits a service")
    r = post(a, "/admin/t/services/new", {"title": "", "area": "agriculture"})
    ok(b"Title is required" in r.data, "admin validation")
    csv_out = a.get("/admin/t/enquiries?export=csv")
    ok(csv_out.mimetype == "text/csv" and tracking.encode() in csv_out.data, "CSV export")
    enq = re.search(r"/admin/t/enquiries/(\d+)", a.get("/admin/t/enquiries?q=" + tracking).get_data(as_text=True)).group(1)
    form = a.get(f"/admin/t/enquiries/{enq}").get_data(as_text=True)
    file_link = re.search(r'href="(/admin/file/[^"]+)"', form).group(1)
    got = a.get(file_link)
    ok(got.status_code == 200 and got.data == b"%PDF-1.4 test", "staff can download the attachment, stored in the database")
    ok("tor" not in file_link and a.get("/admin/t/files").status_code == 200, "stored documents are listed for the super admin")
    ok(c.get(file_link).status_code == 403, "members cannot download attachments")
    post(a, f"/admin/t/enquiries/{enq}", {"name": "Rina", "kind": "proposal", "status": "proposal_sent", "email": "rina@example.org", "tracking": tracking})
    ok("Proposal sent" in c.get(f"/track?no={tracking}&email=rina@example.org").get_data(as_text=True), "status change shows on tracking page")
    ok(a.post("/admin/ai/summarise", data={"text": "call", "_csrf": token(a)}).get_json()["error"], "AI summary explains missing key")

    # --- roles: editor ---
    r = post(a, "/admin/t/users/new", {"email": "ed@example.org", "name": "Ed", "role": "editor", "is_active": "1", "password_hash": "editor-password-1"}, follow_redirects=True)
    ok(b"Saved" in r.data, "super admin creates an editor")
    r = post(a, "/admin/t/users/new", {"email": "ed@example.org", "name": "Dup", "role": "editor", "is_active": "1", "password_hash": "editor-password-1"})
    ok(b"Could not save" in r.data, "duplicate email refused")
    e = app.test_client()
    post(e, "/login", {"email": "ed@example.org", "password": "editor-password-1"})
    ok(e.get("/admin/t/services").status_code == 200, "editor manages services")
    for table in ("users", "audit_log", "enquiries", "funding_calls", "experts", "settings"):
        ok(e.get(f"/admin/t/{table}").status_code == 403, f"editor blocked from {table}")
    post(e, "/admin/t/posts/new", {"title": "Draft by editor", "kind": "news", "published": "1"})
    ok("Draft by editor" not in c.get("/insights").get_data(as_text=True), "editor cannot publish")
    ok("Insights and news" in a.get("/admin/").get_data(as_text=True), "admin sees items waiting for approval")
    ok(post(e, f"/admin/t/services/{row_id}/delete", follow_redirects=True).status_code == 200, "editor deletes a service")
    ok(c.get("/services/soil-testing").status_code == 404, "deleted service is gone")

    # --- audit log and self-protection ---
    log = a.get("/admin/t/audit_log").get_data(as_text=True)
    ok("ed@example.org" in log and "delete" in log, "audit log records staff actions")
    ok(post(a, "/admin/t/audit_log/1/delete").status_code == 403, "audit log cannot be deleted")
    me = re.search(r"/admin/t/users/(\d+)", a.get("/admin/t/users?q=boss").get_data(as_text=True)).group(1)
    r = post(a, f"/admin/t/users/{me}", {"email": "boss@example.org", "role": "member", "is_active": "1"})
    ok(b"cannot remove your own" in r.data, "super admin cannot demote self")

    bilingual(a, c)

    # --- sign out ---
    post(a, "/logout")
    ok(a.get("/admin/").status_code == 302, "sign-out works")
    print(f"All {checks} checks passed.")


if __name__ == "__main__":
    run()

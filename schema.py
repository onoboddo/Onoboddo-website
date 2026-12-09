"""Single source of truth for the database tables.

Each table listed here is created automatically (see db.init_db) and gets a
ready-made screen in the admin panel (see admin.py). To add a field, add one
line here and restart the app: the missing column is added on start-up.

Every text the public sees has an English field and a Bangla field (name
ending in _bn). When the Bangla field is empty the English text is shown.
"""

ROLES = [
    ("member", "Member"),
    ("expert", "Expert"),
    ("client", "Client"),
    ("partner", "Donor or partner"),
    ("researcher", "Researcher"),
    ("editor", "Editor"),
    ("project_manager", "Project manager"),
    ("fundraising", "Fundraising officer"),
    ("finance", "Finance officer"),
    ("admin", "Admin"),
    ("super_admin", "Super admin"),
]
STAFF_ROLES = {"researcher", "editor", "project_manager", "fundraising", "finance", "admin", "super_admin"}
APPROVERS = {"admin", "super_admin"}  # only these roles can publish content

AREAS = [
    ("agriculture", "Agriculture"),
    ("technology", "Technology and AI"),
    ("disaster", "Disaster management"),
    ("implementation", "Implementation"),
    ("training", "Training"),
]
PROJECT_TYPES = [("own", "Own-funded"), ("client", "Client-funded"), ("donor", "Donor-funded"), ("crowd", "Crowdfunded")]
PROJECT_STATUS = [("pipeline", "Pipeline"), ("ongoing", "Ongoing"), ("completed", "Completed")]
ENQUIRY_STATUS = [("new", "New"), ("contacted", "Contacted"), ("proposal_sent", "Proposal sent"), ("won", "Won"), ("lost", "Lost")]
CALL_STAGE = [("new", "New"), ("go", "Go"), ("no_go", "No-go"), ("drafting", "Drafting"), ("submitted", "Submitted"), ("won", "Won"), ("lost", "Lost")]
VISIBILITY = [("public", "Public"), ("members", "Members only"), ("staff", "Staff only")]
PUB_KINDS = [("report", "Report"), ("paper", "Paper"), ("brief", "Policy brief"), ("dataset", "Dataset")]
POST_KINDS = [("insight", "Insight"), ("news", "News")]
JOB_KINDS = [("job", "Job"), ("internship", "Internship"), ("consultant", "Call for experts"), ("tender", "Tender or notice")]
PARTNER_KINDS = [("donor", "Donor"), ("partner", "Partner"), ("client", "Client"), ("academic", "Academic")]
EXPERT_STATUS = [("new", "New"), ("vetted", "Vetted"), ("inactive", "Inactive")]
CAMPAIGN_STATUS = [("draft", "Draft"), ("open", "Open"), ("closed", "Closed")]


def F(name, kind="text", label=None, choices=None, required=False, help=""):
    return {
        "name": name,
        "kind": kind,
        "label": label or name.replace("_", " ").capitalize(),
        "choices": choices,
        "required": required,
        "help": help,
    }


def BN(name, kind="text", label=None):
    """The Bangla twin of a field."""
    return F(name + "_bn", kind, (label or name.replace("_", " ").capitalize()) + " (Bangla)")


IMG = "JPG, PNG, WebP or GIF, up to 2 MB. Leave empty to use the built-in illustration."

# kinds: text, long, md, int, float, bool, date, choice, email, url, fk:<table>, file, image, password, blob
TABLES = {
    "services": {
        "label": "Services", "group": "Content", "roles": {"editor"},
        "list": ["title", "area", "sort", "published"], "search": ["title", "summary", "title_bn"], "order": "sort, id",
        "fields": [
            F("title", required=True), BN("title"),
            F("slug", help="Web address part. Leave empty to create from the title"),
            F("area", "choice", choices=AREAS, required=True),
            F("summary", "long"), BN("summary", "long"),
            F("body", "md", help="Markdown: problem, method, deliverables"), BN("body", "md"),
            F("image_id", "image", label="Image", help=IMG),
            F("sort", "int", label="Order"), F("published", "bool"),
        ],
    },
    "projects": {
        "label": "Projects", "group": "Work", "roles": {"project_manager"},
        "list": ["title", "type", "status", "district", "progress", "published"], "search": ["title", "district", "sector", "funder", "title_bn"],
        "order": "id DESC",
        "fields": [
            F("title", required=True), BN("title"), F("slug"),
            F("type", "choice", choices=PROJECT_TYPES, required=True),
            F("status", "choice", choices=PROJECT_STATUS, required=True),
            F("sector", "choice", choices=AREAS),
            F("district"), BN("district"),
            F("lat", "float", label="Latitude", help="For the map, for example 25.81"), F("lng", "float", label="Longitude"),
            F("start_date", "date"), F("end_date", "date"),
            F("progress", "int", help="0 to 100"),
            F("funder", label="Funded by"), BN("funder", label="Funded by"),
            F("people_reached", "int"), F("hectares", "float"),
            F("summary", "long"), BN("summary", "long"),
            F("body", "md"), BN("body", "md"),
            F("image_id", "image", label="Image", help=IMG), F("published", "bool"),
        ],
    },
    "project_updates": {
        "label": "Project updates", "group": "Work", "roles": {"project_manager"},
        "list": ["title", "project_id", "created_at"], "search": ["title"], "order": "id DESC",
        "fields": [F("project_id", "fk:projects", label="Project", required=True), F("title", required=True), BN("title"),
                   F("body", "md"), BN("body", "md")],
    },
    "publications": {
        "label": "Publications", "group": "Research", "roles": {"researcher"},
        "list": ["title", "year", "theme", "downloads", "published"], "search": ["title", "authors", "abstract", "title_bn"], "order": "year DESC, id DESC",
        "fields": [
            F("title", required=True), BN("title"), F("slug"), F("authors"), BN("authors"), F("year", "int"),
            F("theme", "choice", choices=AREAS), F("kind", "choice", choices=PUB_KINDS),
            F("abstract", "long"), BN("abstract", "long"),
            F("file_url", "url", label="File link", help="Link to the PDF or dataset"),
            F("downloads", "int"), F("published", "bool"),
        ],
    },
    "funding_calls": {
        "label": "Funding calls", "group": "Funding", "roles": {"fundraising"},
        "list": ["title", "donor", "deadline", "stage", "visibility"], "search": ["title", "donor", "eligibility", "title_bn"], "order": "deadline",
        "fields": [
            F("title", required=True), BN("title"), F("donor"), BN("donor"), F("sector", "choice", choices=AREAS),
            F("amount", help="For example: up to USD 500,000"), BN("amount"), F("deadline", "date"),
            F("eligibility", "long"), BN("eligibility", "long"), F("url", "url", label="Link to the call"),
            F("summary", "long", help="Use the AI button below to draft this from the call text"), BN("summary", "long"),
            F("visibility", "choice", choices=VISIBILITY, required=True),
            F("stage", "choice", choices=CALL_STAGE, label="Internal stage"),
            F("lead", label="Lead person"), F("notes", "long", label="Internal notes"),
        ],
    },
    "campaigns": {
        "label": "Campaigns", "group": "Funding", "roles": {"fundraising"},
        "list": ["title", "goal_amount", "raised_amount", "status", "published"], "search": ["title", "title_bn"], "order": "id DESC",
        "fields": [
            F("title", required=True), BN("title"), F("slug"), F("goal_amount", "int", label="Goal (Tk)"),
            F("raised_amount", "int", label="Raised (Tk)"), F("status", "choice", choices=CAMPAIGN_STATUS),
            F("summary", "long"), BN("summary", "long"), F("body", "md"), BN("body", "md"),
            F("image_id", "image", label="Image", help=IMG), F("published", "bool"),
        ],
    },
    "pledges": {
        "label": "Pledges", "group": "Funding", "roles": {"fundraising", "finance"},
        "list": ["name", "campaign_id", "amount", "email", "created_at"], "search": ["name", "email"], "order": "id DESC",
        "fields": [
            F("campaign_id", "fk:campaigns", label="Campaign", required=True), F("name", required=True),
            F("email", "email"), F("phone"), F("amount", "int", label="Amount (Tk)"), F("message", "long"),
        ],
    },
    "partners": {
        "label": "Partners and donors", "group": "Funding", "roles": {"fundraising", "editor"},
        "list": ["name", "kind", "sort"], "search": ["name", "name_bn"], "order": "sort, id",
        "fields": [F("name", required=True), BN("name"), F("kind", "choice", choices=PARTNER_KINDS), F("url", "url", label="Website"),
                   F("image_id", "image", label="Logo", help="JPG, PNG, WebP or GIF, up to 2 MB."), F("sort", "int", label="Order")],
    },
    "posts": {
        "label": "Insights and news", "group": "Content", "roles": {"editor", "researcher"},
        "list": ["title", "kind", "published_at", "published"], "search": ["title", "summary", "title_bn"], "order": "published_at DESC, id DESC",
        "fields": [
            F("title", required=True), BN("title"), F("slug"), F("kind", "choice", choices=POST_KINDS, required=True),
            F("summary", "long"), BN("summary", "long"), F("body", "md"), BN("body", "md"),
            F("author"), BN("author"), F("published_at", "date", label="Date"),
            F("image_id", "image", label="Image", help=IMG), F("published", "bool"),
        ],
    },
    "events": {
        "label": "Events", "group": "Content", "roles": {"editor"},
        "list": ["title", "date", "place", "published"], "search": ["title", "place", "title_bn"], "order": "date DESC",
        "fields": [F("title", required=True), BN("title"), F("slug"), F("date", "date"), F("place"), BN("place"),
                   F("summary", "long"), BN("summary", "long"), F("body", "md"), BN("body", "md"),
                   F("image_id", "image", label="Image", help=IMG), F("published", "bool")],
    },
    "registrations": {
        "label": "Event registrations", "group": "People", "roles": {"editor"},
        "list": ["name", "event_id", "email", "created_at"], "search": ["name", "email"], "order": "id DESC",
        "fields": [F("event_id", "fk:events", label="Event", required=True), F("name", required=True), F("email", "email"), F("phone"), F("organisation")],
    },
    "jobs": {
        "label": "Careers and notices", "group": "People", "roles": {"editor"},
        "list": ["title", "kind", "deadline", "published"], "search": ["title", "title_bn"], "order": "deadline DESC",
        "fields": [F("title", required=True), BN("title"), F("slug"), F("kind", "choice", choices=JOB_KINDS),
                   F("deadline", "date"), F("body", "md"), BN("body", "md"), F("published", "bool")],
    },
    "applications": {
        "label": "Applications", "group": "People", "roles": set(),
        "list": ["name", "job_id", "email", "created_at"], "search": ["name", "email"], "order": "id DESC",
        "fields": [F("job_id", "fk:jobs", label="Position", required=True), F("name", required=True), F("email", "email"), F("phone"),
                   F("cover", "long", label="Cover note"), F("cv_path", "file", label="CV")],
    },
    "experts": {
        "label": "Expert roster", "group": "People", "roles": set(),
        "list": ["name", "sector", "district", "years", "status"], "search": ["name", "skills", "district", "email"], "order": "id DESC",
        "fields": [
            F("name", required=True), F("email", "email"), F("phone"),
            F("sector", "choice", choices=AREAS), F("district"), F("years", "int", label="Years of experience"),
            F("daily_rate", "int", label="Daily rate (Tk)"), F("skills", "long"), F("cv_path", "file", label="CV"),
            F("status", "choice", choices=EXPERT_STATUS), F("notes", "long", label="Internal notes"),
        ],
    },
    "enquiries": {
        "label": "Enquiries", "group": "People", "roles": {"fundraising"},
        "list": ["tracking", "name", "organisation", "kind", "status", "created_at"], "search": ["tracking", "name", "organisation", "email", "message"],
        "order": "id DESC",
        "fields": [
            F("tracking", label="Tracking number", help="Leave empty: it is created automatically"),
            F("kind", "choice", choices=[("proposal", "Proposal request"), ("contact", "Contact"), ("partner", "Partnership")]),
            F("name", required=True), F("organisation"), F("email", "email"), F("phone"),
            F("service_area", "choice", choices=AREAS), F("district"), F("budget"), F("deadline", "date"),
            F("message", "long"), F("file_path", "file", label="Attachment"),
            F("status", "choice", choices=ENQUIRY_STATUS), F("notes", "long", label="Internal notes"),
        ],
    },
    "team": {
        "label": "Team", "group": "Content", "roles": {"editor"},
        "list": ["name", "role_title", "sort", "published"], "search": ["name", "name_bn"], "order": "sort, id",
        "fields": [F("name", required=True), BN("name"), F("role_title", label="Role"), BN("role_title", label="Role"),
                   F("sector", "choice", choices=AREAS), F("bio", "long"), BN("bio", "long"),
                   F("image_id", "image", label="Photo", help="JPG, PNG, WebP or GIF, up to 2 MB."),
                   F("sort", "int", label="Order"), F("published", "bool")],
    },
    "faqs": {
        "label": "FAQs", "group": "Content", "roles": {"editor"},
        "list": ["question", "sort"], "search": ["question", "answer", "question_bn"], "order": "sort, id",
        "fields": [F("question", required=True), BN("question"), F("answer", "long", required=True), BN("answer", "long"), F("sort", "int", label="Order")],
    },
    "pages": {
        "label": "Pages and policies", "group": "Content", "roles": {"editor"},
        "list": ["title", "slug"], "search": ["title"], "order": "id",
        "fields": [F("title", required=True), BN("title"), F("slug", required=True), F("body", "md"), BN("body", "md")],
    },
    "subscribers": {
        "label": "Newsletter subscribers", "group": "People", "roles": {"editor"},
        "list": ["email", "created_at"], "search": ["email"], "order": "id DESC",
        "fields": [F("email", "email", required=True)],
    },
    "settings": {
        "label": "Site settings", "group": "Site", "roles": set(),
        "list": ["label", "value", "value_bn"], "search": ["key", "label", "value"], "order": "id",
        "fields": [F("label", label="What it is"), F("key", required=True, help="Used by the pages. Do not change"),
                   F("value", "long", label="English or common value"), F("value_bn", "long", label="Bangla value"),
                   F("image_id", "image", label="Image", help="Only for image settings such as the home page picture.")],
    },
    "texts": {
        "label": "Interface text", "group": "Site", "roles": set(),
        "list": ["key", "en", "bn"], "search": ["key", "en", "bn"], "order": "key",
        "fields": [F("key", label="Original text", required=True, help="Identifies the text on the pages. Do not change"),
                   F("en", "long", label="English shown"), F("bn", "long", label="Bangla shown")],
    },
    "media": {
        "label": "Image library", "group": "Site", "roles": {"editor", "project_manager"}, "no_add": True,
        "list": ["name", "content_type", "created_at"], "search": ["name"], "order": "id DESC",
        "fields": [F("name"), F("content_type", label="Type"), F("data", "blob")],
    },
    "files": {
        "label": "Uploaded documents", "group": "System", "roles": set(), "super_only": True, "readonly": True,
        "list": ["name", "content_type", "created_at"], "search": ["name"], "order": "id DESC",
        "fields": [F("name"), F("content_type", label="Type"), F("data", "blob")],
    },
    "users": {
        "label": "Users and roles", "group": "System", "roles": set(), "super_only": True,
        "list": ["email", "name", "role", "is_active"], "search": ["email", "name"], "order": "id",
        "fields": [
            F("email", "email", required=True), F("name"),
            F("role", "choice", choices=ROLES, required=True), F("is_active", "bool", label="Active"),
            F("password_hash", "password", label="New password", help="Leave empty to keep the current password. Minimum 10 characters."),
        ],
    },
    "audit_log": {
        "label": "Audit log", "group": "System", "roles": set(), "super_only": True, "readonly": True,
        "list": ["created_at", "user_email", "action", "table_name", "row_id"], "search": ["user_email", "table_name"], "order": "id DESC",
        "fields": [F("user_email"), F("action"), F("table_name"), F("row_id", "int")],
    },
    "chat_log": {
        "label": "AI assistant log", "group": "System", "roles": set(), "readonly": True,
        "list": ["created_at", "question", "mode"], "search": ["question"], "order": "id DESC",
        "fields": [F("session"), F("question", "long"), F("answer", "long"), F("mode")],
    },
}

SQL_TYPES = {"int": "INTEGER", "bool": "INTEGER", "float": "REAL", "image": "INTEGER", "blob": "BLOB"}


def sql_type(kind):
    if kind.startswith("fk:"):
        return "INTEGER"
    return SQL_TYPES.get(kind, "TEXT")


def can_manage(user, table):
    """True if this user may create, edit and delete rows of this table."""
    if not user or not user.get("is_active"):
        return False
    spec = TABLES.get(table)
    if not spec:
        return False
    role = user["role"]
    if role == "super_admin":
        return True
    if spec.get("super_only"):
        return False
    return role == "admin" or role in spec["roles"]

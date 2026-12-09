# Onoboddo website

Python (Flask) + PostgreSQL. Public multi-page site, forms, member accounts, role-based admin panel, AI assistant, and a full English and Bangla version with one toggle.

## What is in this release

| Area | Included |
| --- | --- |
| Public pages | Home, About and team, Services (list, detail, service finder), Projects (list, filters, map, detail), Research (library, detail, download counter, citation), Funding hub (calls, campaigns, partners), Insights and news, Events, Careers, FAQ, policies, search |
| Forms | Request a proposal (with file and tracking number), tracking page, contact, expert roster (with CV), event registration, job application, campaign pledge, newsletter |
| Accounts | Sign up, sign in, personal dashboard; members see members-only funding calls |
| Admin panel (`/admin`) | Dashboard, one manage screen per table, search, CSV export, draft and publish approval, users and roles, audit log, private file download |
| Roles | member, expert, client, partner, researcher, editor, project manager, fundraising officer, finance officer, admin, super admin |
| AI | Site assistant (answers only from published content), service finder, funding-call summary helper for staff |
| Languages | EN / বাংলা toggle on every page. In Bangla mode all interface words, content, numbers and dates are Bangla; in English mode all are English |
| Images | Eight built-in illustrations; staff upload their own pictures for services, projects, posts, events, campaigns, team, partner logos and the home page |
| Safety | CSRF protection, hashed passwords, sign-in and form throttling, spam trap, upload type and size limits, security headers |

Not in this release: online payment (campaigns record pledges only), client and donor portals, email sending, two-step login. See "Next steps".

## Test status

- `python tests/test_site.py` runs 347 end-to-end checks on SQLite; all pass. They include: no English word on any public page in Bangla mode, no Bangla word in English mode, image upload, and adding a record to every table from the admin panel.
- **PostgreSQL has not been run yet.** The code is written for PostgreSQL through `psycopg`, but the build machine had no PostgreSQL driver, so the first run against a real database is your first PostgreSQL test. Run the test steps below on your server after deploying.
- The Gemini API call and Supabase Storage upload were not called against the live services for the same reason.

## Run on your computer

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                     # then edit .env
export $(grep -v '^#' .env | xargs)                      # Windows: set the variables by hand
python seed.py                                           # creates the Super admin and starter content
python app.py                                            # http://localhost:5000
```

Without `DATABASE_URL` the app uses a local SQLite file, which is fine for trying it out. Set `DATABASE_URL` to use PostgreSQL.

## Deploy at no cost: Render (web) + Neon (PostgreSQL)

1. **Database.** Create a free Neon project (no card). Copy the *pooled* connection string (host contains `-pooler`, ends with `sslmode=require`). This is `DATABASE_URL`.
2. **Code.** Put this folder in a private GitHub repository owned by the company.
3. **Web service.** On Render choose New, Blueprint, pick the repository (`render.yaml` is included).
4. **Environment variables** on Render: `DATABASE_URL`, `ADMIN_EMAIL`, `ADMIN_PASSWORD` (optional `GEMINI_API_KEY`). `SECRET_KEY` is generated automatically.
5. Open `/healthz/db` once; it must say the database is reachable. Then sign in at `/login` and change the password under Users and roles.
6. **Keep it awake.** Point a free uptime monitor at `https://your-site/healthz` every 5 minutes. That page does not touch the database, so Neon can still sleep and save its free hours.
7. **Domain.** Add your domain in Render's custom domain settings and point DNS to it.

Uploads (images, CVs) are stored in the database, so they count toward Neon's 1 GB. Keep images small (the admin limit is 2 MB).

Do not use Render's own free Postgres: it expires after 30 days. Supabase Free also works as `DATABASE_URL`, but it pauses after 7 days of inactivity.

Free-plan limits (check each provider; they change): Render free web services sleep after 15 minutes idle and wake in about a minute; Neon Free has 100 compute-hours and 1 GB per project and wakes from idle in under a second.

## First hour after deploying

1. Site settings: add phone, WhatsApp number (digits only, with country code), email, address.
2. Replace or delete every item marked `[Sample]`, then set `sample_notice` to `0` in Site settings to hide the yellow bar.
3. Rewrite the About page and have a lawyer review the policy pages.
4. Create staff users with the right roles.
5. Submit one proposal request with a PDF and download it from the admin panel; this confirms database and storage both work.

## Two languages

- Every public text field in the admin panel has an English box and a Bangla box. If the Bangla box is empty, the English text is shown, so fill both.
- Interface words (menus, buttons, messages) are listed under **Site > Interface text**. Change the English or the Bangla there; leave the "Original text" column as it is.
- Headline, introduction, address, office hours and links are under **Site > Site settings**, each with an English and a Bangla value.
- A developer adds new interface words in the templates as `t('English text')` and the Bangla in `i18n.py`; the test fails if a Bangla translation is missing.
- The admin panel itself is in English.

## Images

- The pictures in `static/img/` are original illustrations made for this site. Replace them with your own field photographs when you have them, with the consent of the people shown.
- Staff upload JPG, PNG, WebP or GIF up to 2 MB from the Image field of any record. Uploads are stored in the database (table `media`), so they survive restarts on free hosting. They count toward the database size limit, so resize photos to about 1600 px wide before uploading.
- **Site > Image library** lists every uploaded image.

## AI assistant

- Works without any key: it searches published content and shows the best match with links.
- Set `GEMINI_API_KEY` to have a model write the answer from those passages. `GEMINI_MODEL` names the model; check Google's current model list, as names change.
- Each visitor is limited to `AI_DAILY_LIMIT_PER_VISITOR` questions a day. Chats are stored in "AI assistant log".
- Do not paste confidential client or beneficiary data into the funding-call helper on a free AI plan.

## How the code is organised

| File | Purpose |
| --- | --- |
| `schema.py` | Every table, field, role and permission. Add a field here and it appears in the database and the admin form after a restart |
| `db.py` | Database access; PostgreSQL in production, SQLite locally |
| `app.py` | Public pages, forms, accounts, assistant API |
| `admin.py` | Admin panel |
| `auth.py` | Sign-in, roles, CSRF, throttling, audit |
| `ai.py` | Search over site content, Gemini calls |
| `storage.py` | Uploaded documents: database table (or Supabase Storage) |
| `i18n.py` | Bangla interface words, Bangla digits and dates |
| `seed.py` | Super admin and starter content in both languages |
| `templates/`, `static/` | Pages, styles, scripts |

## Legal points before switching on fund-raising

- Receiving foreign donations in Bangladesh generally needs NGO Affairs Bureau registration; a private company is paid under contracts.
- Collecting money from the public online needs legal advice first.

The campaign pages therefore record pledges and take no payment.

## Next steps

1. Email notifications for new enquiries and status changes.
2. Two-step login for staff.
3. Payment gateway for training fees and, after legal clearance, donations.
4. Client and donor sign-in areas with project files.
5. Member alerts for new funding calls.

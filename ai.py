"""AI features.

The assistant answers only from content published on this site. It first finds
the most relevant passages in the database, then (if GEMINI_API_KEY is set)
asks the model to write an answer from those passages. Without a key, or if
the model call fails, it returns the matching passages themselves, so the
feature keeps working at zero cost.
"""
import os
import re

import requests

import db
import i18n

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip()
DAILY_LIMIT = int(os.environ.get("AI_DAILY_LIMIT_PER_VISITOR", "20"))

STOP = set("the a an and or of to in on for with is are was be can do does how what which who we you your our i me my it this that from at by as about have has".split())

SOURCES = [
    # table, label, title column, summary column, other searched columns, url builder, extra WHERE
    ("services", "Services", "title", "summary", ["body"], lambda r: f"/services/{r['slug']}", "published = 1"),
    ("projects", "Projects", "title", "summary", ["body", "district", "funder"], lambda r: f"/projects/{r['slug']}", "published = 1"),
    ("posts", "Insights and news", "title", "summary", ["body"], lambda r: f"/insights/{r['slug']}", "published = 1"),
    ("publications", "Publications", "title", "abstract", ["authors"], lambda r: f"/research/{r['slug']}", "published = 1"),
    ("faqs", "FAQ", "question", "answer", [], lambda r: "/faq", "1 = 1"),
    ("pages", "Pages", "title", "body", [], lambda r: f"/page/{r['slug']}", "1 = 1"),
    ("events", "Events", "title", "summary", ["place", "body"], lambda r: f"/events/{r['slug']}", "published = 1"),
    ("jobs", "Careers", "title", "body", [], lambda r: f"/careers/{r['slug']}", "published = 1"),
]


def tokens(text):
    words = re.findall(r"[\w\u0980-\u09FF]+", (text or "").lower())
    return [w for w in words if len(w) > 2 and w not in STOP]


def _plain(text):
    return re.sub(r"\s+", " ", re.sub(r"[#*_>`\[\]]", "", text or "")).strip()


def retrieve(question, limit=5, only=None, lang="en"):
    """Rank published content by how many of the question's words it contains.

    English and Bangla text are both searched; titles and summaries come back
    in the visitor's language.
    """
    q = set(tokens(question))
    if not q:
        return []
    found = []
    for table, label, title_col, show_col, extra, url, where in SOURCES:
        if only and table not in only:
            continue
        for row in db.query(f"SELECT * FROM {table} WHERE {where}"):
            titles = f"{row.get(title_col) or ''} {row.get(title_col + '_bn') or ''}"
            cols = [show_col] + extra
            text = " ".join(str(row.get(c) or "") + " " + str(row.get(c + "_bn") or "") for c in cols)
            score = 3 * len(q & set(tokens(titles))) + len(q & set(tokens(text)))
            if score:
                found.append({
                    "score": score, "table": table, "label": label, "url": url(row), "row": row,
                    "title": i18n.pick(row, title_col, lang), "text": _plain(i18n.pick(row, show_col, lang))[:700],
                })
    found.sort(key=lambda x: -x["score"])
    return found[:limit]


def _gemini(prompt, max_tokens=500):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    resp = requests.post(
        url,
        headers={"x-goog-api-key": GEMINI_API_KEY, "Content-Type": "application/json"},
        json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.2, "maxOutputTokens": max_tokens}},
        timeout=20,
    )
    resp.raise_for_status()
    data = resp.json()
    return data["candidates"][0]["content"]["parts"][0]["text"].strip()


def answer(question, lang="en"):
    question = (question or "").strip()[:500]
    hits = retrieve(question, lang=lang)
    sources = [{"title": h["title"], "url": h["url"]} for h in hits]
    if not hits:
        return {"answer": i18n.t("I could not find this on our site. Please use the contact page and a person will reply."),
                "sources": [], "mode": "none"}
    if GEMINI_API_KEY:
        context = "\n\n".join(f"[{i + 1}] {h['title']}: {h['text']}" for i, h in enumerate(hits))
        prompt = (
            "You are the website assistant of Onoboddo, a consultancy in agriculture, technology and disaster management "
            "in Bangladesh. Answer the visitor's question using ONLY the passages below. If the passages do not contain "
            "the answer, say you do not know and suggest the contact page. Do not invent projects, clients, prices or "
            f"numbers. Keep it under 120 words. Reply in {'Bangla' if lang == 'bn' else 'English'}.\n\n"
            f"Passages:\n{context}\n\nQuestion: {question}"
        )
        try:
            return {"answer": _gemini(prompt), "sources": sources, "mode": "ai"}
        except Exception:
            pass  # fall through to the search-only answer
    top = hits[0]
    return {"answer": f"{i18n.t('Here is what I found on our site:')} {top['title']}. {top['text'][:300]}", "sources": sources, "mode": "search"}


def summarise_call(text):
    """Staff tool: turn a long funding call into a short structured summary."""
    text = (text or "").strip()[:12000]
    if not text:
        return None, "Paste the call text first."
    if not GEMINI_API_KEY:
        return None, "Set GEMINI_API_KEY to use the AI summary."
    prompt = (
        "Summarise this funding call for a Bangladeshi consultancy working in agriculture, technology and disaster "
        "management. Use exactly these headings, one short line each: Purpose; Who can apply; Amount; Deadline; "
        "Fit for us (high, medium or low, with one reason). Use only what the text says; write 'not stated' if missing.\n\n"
        + text
    )
    try:
        return _gemini(prompt, 400), None
    except Exception as exc:
        return None, f"The AI service did not answer ({type(exc).__name__}). Try again later."

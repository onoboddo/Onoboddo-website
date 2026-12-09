"""First-time set-up: creates the Super admin and starter content in English and Bangla.

    ADMIN_EMAIL=you@example.org ADMIN_PASSWORD='a-long-password' python seed.py

Safe to run again: it only adds what is missing. Everything marked [Sample]
(Bangla: [নমুনা]) is placeholder content to replace or delete in the admin
panel before launch.
"""
import datetime
import os
import secrets
import sys

import auth
import db
import i18n
from app import create_app

D = datetime.date.today()


def days(n):
    return (D + datetime.timedelta(days=n)).isoformat()


# key, label shown to staff, English value, Bangla value
SETTINGS = [
    ("tagline", "Home page headline", "From advice to action in agriculture, technology and disaster management.",
     "কৃষি, প্রযুক্তি ও দুর্যোগ ব্যবস্থাপনায় পরামর্শ থেকে বাস্তবায়ন।"),
    ("intro", "Home page introduction", "Onoboddo is a Bangladeshi consultancy that studies the problem, designs the answer, finds the funding and builds it on the ground.",
     "অনবদ্য একটি বাংলাদেশি পরামর্শক প্রতিষ্ঠান। আমরা সমস্যা বিশ্লেষণ করি, সমাধানের নকশা করি, অর্থায়ন খুঁজি এবং মাঠে তা বাস্তবায়ন করি।"),
    ("hero_image", "Home page picture (upload an image)", "", ""),
    ("phone", "Phone number", "", ""),
    ("whatsapp", "WhatsApp number (digits only, with country code)", "", ""),
    ("email", "Contact email", "", ""),
    ("address", "Office address", "Dhaka, Bangladesh", "ঢাকা, বাংলাদেশ"),
    ("office_hours", "Office hours", "Sunday to Thursday, 9 am to 5 pm", "রবি থেকে বৃহস্পতিবার, সকাল ৯টা থেকে বিকেল ৫টা"),
    ("facebook", "Facebook page link", "", ""),
    ("linkedin", "LinkedIn page link", "", ""),
    ("youtube", "YouTube channel link", "", ""),
    ("sample_notice", "Show the sample-content bar (1 = yes, 0 = no)", "1", ""),
]

ABOUT_EN = """## Who we are

Onoboddo brings three strengths under one roof: **agriculture**, **technology** and **disaster management**.

## How we work

1. **Consultancy**: studies, designs, proposals and training.
2. **Implementation**: we build and supervise what we design.
3. **Own projects**: we invest our own funds and raise funds for projects we believe in.
4. **Research wing**: we publish what we learn.
5. **Funding hub**: we track foreign-assisted funding and build partnerships.

*Replace this text with your own story, legal registration details and values.*"""
ABOUT_BN = """## আমরা কারা

অনবদ্য তিনটি শক্তিকে এক ছাদের নিচে এনেছে: **কৃষি**, **প্রযুক্তি** ও **দুর্যোগ ব্যবস্থাপনা**।

## আমরা যেভাবে কাজ করি

1. **পরামর্শ সেবা**: সমীক্ষা, নকশা, প্রস্তাবনা ও প্রশিক্ষণ।
2. **বাস্তবায়ন**: যা নকশা করি, তা নিজেরাই নির্মাণ ও তদারকি করি।
3. **নিজস্ব প্রকল্প**: যে প্রকল্পে আমাদের আস্থা আছে, সেখানে নিজস্ব তহবিল বিনিয়োগ করি এবং তহবিল সংগ্রহ করি।
4. **গবেষণা শাখা**: যা শিখি, তা প্রকাশ করি।
5. **অর্থায়ন কেন্দ্র**: বৈদেশিক সহায়তাপুষ্ট অর্থায়নের খোঁজ রাখি এবং অংশীদারত্ব গড়ি।

*এই লেখাটি বদলে নিজেদের গল্প, নিবন্ধনের তথ্য ও মূল্যবোধ লিখুন।*"""

PAGES = [
    ("about", "About Onoboddo", "অনবদ্য সম্পর্কে", ABOUT_EN, ABOUT_BN),
    ("privacy", "Privacy policy", "গোপনীয়তা নীতি",
     "*Draft. Have a lawyer review this page before launch.*\n\nWe collect only what you give us in forms: name, contact details, "
     "messages and files such as CVs. We use it to answer you and to consider you for assignments. We do not sell it. "
     "Ask us to see, correct or delete your data through the contact page.",
     "*খসড়া। সাইট চালুর আগে একজন আইনজীবীকে দিয়ে পাতাটি দেখিয়ে নিন।*\n\nফর্মে আপনি যা দেন, আমরা শুধু সেটুকুই সংগ্রহ করি: নাম, যোগাযোগের তথ্য, "
     "বার্তা এবং সিভির মতো ফাইল। উত্তর দেওয়া এবং কাজের জন্য বিবেচনা করতেই এগুলো ব্যবহার করি। আমরা এসব তথ্য বিক্রি করি না। "
     "নিজের তথ্য দেখতে, সংশোধন করতে বা মুছে ফেলতে যোগাযোগ পাতার মাধ্যমে জানান।"),
    ("terms", "Terms of use", "ব্যবহারের শর্তাবলি",
     "*Draft. Have a lawyer review this page before launch.*\n\nContent on this site is for general information. "
     "The AI assistant gives general answers and is not professional advice.",
     "*খসড়া। সাইট চালুর আগে একজন আইনজীবীকে দিয়ে পাতাটি দেখিয়ে নিন।*\n\nএই সাইটের তথ্য সাধারণ ধারণার জন্য। "
     "এআই সহকারী সাধারণ উত্তর দেয়; এটি পেশাদার পরামর্শ নয়।"),
    ("safeguarding", "Safeguarding", "সুরক্ষা নীতি",
     "*Draft.* Onoboddo does not tolerate abuse or exploitation by its staff, experts or partners. Report any concern through the complaints page.",
     "*খসড়া।* অনবদ্য তার কর্মী, বিশেষজ্ঞ বা সহযোগীদের দ্বারা কোনো ধরনের নির্যাতন বা শোষণ সহ্য করে না। যেকোনো উদ্বেগ অভিযোগ পাতার মাধ্যমে জানান।"),
    ("complaints", "Complaints and feedback", "অভিযোগ ও মতামত",
     "*Draft.* Tell us about a concern through the contact page. Mark it confidential if you wish. Add a dedicated phone number and email here.",
     "*খসড়া।* যোগাযোগ পাতার মাধ্যমে আপনার উদ্বেগ জানান। চাইলে গোপনীয় হিসেবে চিহ্নিত করুন। এখানে একটি নির্দিষ্ট ফোন নম্বর ও ইমেইল যোগ করুন।"),
]

# area, title, title_bn, summary, summary_bn, body, body_bn
SERVICES = [
    ("agriculture", "Irrigation and water management", "সেচ ও পানি ব্যবস্থাপনা",
     "Design of efficient irrigation: solar, drip, sprinkler, buried pipe and alternate wetting and drying.",
     "সৌর, ড্রিপ, স্প্রিংকলার, ভূগর্ভস্থ পাইপ এবং পর্যায়ক্রমে ভেজানো-শুকানো পদ্ধতিসহ দক্ষ সেচ ব্যবস্থার নকশা।",
     "## The problem\n\nWater is getting scarcer and pumping is getting costlier.\n\n## What we do\n\n- Water need and source assessment\n- System design and costing\n- Installation supervision and farmer training\n\n## What you get\n\nA costed design, drawings, and a system that works after hand-over.",
     "## সমস্যা\n\nপানি কমে আসছে, আর সেচের খরচ বাড়ছে।\n\n## আমরা যা করি\n\n- পানির চাহিদা ও উৎস নিরূপণ\n- সেচ ব্যবস্থার নকশা ও ব্যয় প্রাক্কলন\n- স্থাপন কাজের তদারকি ও কৃষক প্রশিক্ষণ\n\n## আপনি যা পাবেন\n\nখরচসহ নকশা, ড্রয়িং এবং হস্তান্তরের পরও সচল থাকে এমন একটি ব্যবস্থা।"),
    ("agriculture", "Integrated farming and farm set-up", "সমন্বিত খামার স্থাপন",
     "Planning and set-up of crop, fish, livestock and agroforestry farms that pay for themselves.",
     "ফসল, মাছ, গবাদিপশু ও কৃষি-বনায়ন নিয়ে লাভজনক সমন্বিত খামারের পরিকল্পনা ও স্থাপন।",
     "## What we do\n\n- Site and soil assessment\n- Farm layout and enterprise mix\n- Business plan and cash-flow\n- Set-up, staffing and first-season support",
     "## আমরা যা করি\n\n- জমি ও মাটি পরীক্ষা\n- খামারের বিন্যাস ও উপযুক্ত খাত নির্বাচন\n- ব্যবসায়িক পরিকল্পনা ও নগদ প্রবাহ\n- স্থাপন, জনবল এবং প্রথম মৌসুমে সহায়তা"),
    ("agriculture", "Farm mechanization and value chains", "কৃষি যান্ত্রিকীকরণ ও ভ্যালু চেইন",
     "Machinery service models, post-harvest handling, storage and market linkage studies.",
     "কৃষিযন্ত্র সেবা মডেল, ফসল-পরবর্তী ব্যবস্থাপনা, সংরক্ষণ ও বাজার সংযোগ সমীক্ষা।",
     "## What we do\n\n- Mechanization needs and service-hub models\n- Pack house and small cold storage design\n- Value chain and market studies",
     "## আমরা যা করি\n\n- যান্ত্রিকীকরণের চাহিদা ও সেবা কেন্দ্রের মডেল\n- প্যাক হাউস ও ছোট হিমাগারের নকশা\n- ভ্যালু চেইন ও বাজার সমীক্ষা"),
    ("technology", "AI tools and AI support for organisations", "প্রতিষ্ঠানের জন্য এআই টুল ও সহায়তা",
     "AI assistants, document search and reporting tools built for NGOs and development projects, with training for staff.",
     "এনজিও ও উন্নয়ন প্রকল্পের জন্য এআই সহকারী, নথি অনুসন্ধান ও প্রতিবেদন তৈরির টুল এবং কর্মী প্রশিক্ষণ।",
     "## What we do\n\n- Find where AI saves real time in your work\n- Build and set up the tool with your documents\n- Rules for safe use of data\n- Staff training and ongoing support",
     "## আমরা যা করি\n\n- আপনার কাজে এআই কোথায় সত্যিই সময় বাঁচায়, তা খুঁজে বের করা\n- আপনার নথি দিয়ে টুল তৈরি ও চালু করা\n- তথ্যের নিরাপদ ব্যবহারের নিয়ম\n- কর্মী প্রশিক্ষণ ও চলমান সহায়তা"),
    ("technology", "Data systems, GIS and dashboards", "ডেটা সিস্টেম, জিআইএস ও ড্যাশবোর্ড",
     "Monitoring systems, maps and dashboards that turn field data into decisions.",
     "মাঠের তথ্যকে সিদ্ধান্তে রূপ দিতে পরিবীক্ষণ ব্যবস্থা, মানচিত্র ও ড্যাশবোর্ড।",
     "## What we do\n\n- Mobile data collection\n- GIS and remote-sensing maps\n- Monitoring and evaluation dashboards\n- Websites and management information systems",
     "## আমরা যা করি\n\n- মোবাইলে তথ্য সংগ্রহ\n- জিআইএস ও রিমোট সেন্সিং মানচিত্র\n- পরিবীক্ষণ ও মূল্যায়ন ড্যাশবোর্ড\n- ওয়েবসাইট ও ব্যবস্থাপনা তথ্য ব্যবস্থা"),
    ("disaster", "Disaster risk assessment and preparedness", "দুর্যোগ ঝুঁকি নিরূপণ ও প্রস্তুতি",
     "Risk assessments, contingency plans and preparedness systems for communities, NGOs and businesses.",
     "জনগোষ্ঠী, এনজিও ও ব্যবসা প্রতিষ্ঠানের জন্য ঝুঁকি নিরূপণ, আপদকালীন পরিকল্পনা ও প্রস্তুতি ব্যবস্থা।",
     "## What we do\n\n- Hazard, vulnerability and capacity assessment\n- Contingency and business continuity plans\n- Simulation exercises and training",
     "## আমরা যা করি\n\n- আপদ, বিপদাপন্নতা ও সক্ষমতা নিরূপণ\n- আপদকালীন ও ব্যবসা সচল রাখার পরিকল্পনা\n- মহড়া ও প্রশিক্ষণ"),
    ("disaster", "Early warning and climate resilience", "আগাম সতর্কতা ও জলবায়ু সহনশীলতা",
     "Early warning and anticipatory action design, and climate-resilient livelihoods and infrastructure.",
     "আগাম সতর্কতা ও আগাম পদক্ষেপের নকশা এবং জলবায়ু-সহনশীল জীবিকা ও অবকাঠামো।",
     "## What we do\n\n- Early warning message and delivery design\n- Anticipatory action triggers and plans\n- Flood- and salinity-resilient farming and housing",
     "## আমরা যা করি\n\n- আগাম সতর্কবার্তা ও তা পৌঁছানোর ব্যবস্থার নকশা\n- আগাম পদক্ষেপের সূচক ও পরিকল্পনা\n- বন্যা ও লবণাক্ততা-সহনশীল কৃষি ও বসতঘর"),
    ("implementation", "Turnkey project implementation", "পূর্ণাঙ্গ প্রকল্প বাস্তবায়ন",
     "We deliver the whole project: design, procurement, construction or roll-out, supervision and hand-over.",
     "নকশা, ক্রয়, নির্মাণ, তদারকি ও হস্তান্তরসহ পুরো প্রকল্প আমরা বাস্তবায়ন করি।",
     "## What we do\n\n- Detailed design and bill of quantities\n- Procurement and contractor management\n- Site supervision and quality control\n- Hand-over, training and maintenance plan",
     "## আমরা যা করি\n\n- বিস্তারিত নকশা ও পরিমাণ-তালিকা\n- ক্রয় ও ঠিকাদার ব্যবস্থাপনা\n- কাজের তদারকি ও মান নিয়ন্ত্রণ\n- হস্তান্তর, প্রশিক্ষণ ও রক্ষণাবেক্ষণ পরিকল্পনা"),
    ("training", "Training and capacity building", "প্রশিক্ষণ ও সক্ষমতা উন্নয়ন",
     "Practical courses for field staff, managers and farmers in all three of our fields.",
     "আমাদের তিন ক্ষেত্রেই মাঠকর্মী, ব্যবস্থাপক ও কৃষকদের জন্য হাতে-কলমে প্রশিক্ষণ।",
     "## What we do\n\n- Training needs assessment\n- Course design in Bangla and English\n- Delivery, follow-up coaching and evaluation",
     "## আমরা যা করি\n\n- প্রশিক্ষণ চাহিদা নিরূপণ\n- বাংলা ও ইংরেজিতে কোর্স তৈরি\n- প্রশিক্ষণ পরিচালনা, পরবর্তী সহায়তা ও মূল্যায়ন"),
]

# title, title_bn, type, status, sector, district, district_bn, lat, lng, progress, people, hectares, funder, funder_bn
PROJECTS = [
    ("[Sample] Solar irrigation for char farmers", "[নমুনা] চরের কৃষকদের জন্য সৌর সেচ", "own", "ongoing", "agriculture",
     "Kurigram", "কুড়িগ্রাম", 25.81, 89.64, 45, 1200, 80.0, "Onoboddo own funds", "অনবদ্যের নিজস্ব তহবিল"),
    ("[Sample] Flood early warning for haor villages", "[নমুনা] হাওরের গ্রামে বন্যার আগাম সতর্কতা", "donor", "pipeline", "disaster",
     "Sunamganj", "সুনামগঞ্জ", 25.07, 91.40, 0, 0, None, "To be confirmed", "চূড়ান্ত হয়নি"),
    ("[Sample] AI report assistant for an NGO", "[নমুনা] একটি এনজিওর জন্য এআই প্রতিবেদন সহকারী", "client", "completed", "technology",
     "Dhaka", "ঢাকা", 23.78, 90.40, 100, 60, None, "Client", "ক্লায়েন্ট"),
]

FAQS = [
    ("What does Onoboddo do?", "অনবদ্য কী করে?",
     "Consultancy, implementation, research and fund-raising support in agriculture, technology and disaster management.",
     "কৃষি, প্রযুক্তি ও দুর্যোগ ব্যবস্থাপনায় পরামর্শ, বাস্তবায়ন, গবেষণা ও তহবিল সংগ্রহে সহায়তা।"),
    ("How do I request a proposal?", "প্রস্তাব কীভাবে চাইব?",
     "Use the Request a proposal page. You receive a tracking number and can follow the status.",
     "\"প্রস্তাব চেয়ে পাঠান\" পাতাটি ব্যবহার করুন। একটি ট্র্যাকিং নম্বর পাবেন এবং অবস্থা অনুসরণ করতে পারবেন।"),
    ("Can I join as a consultant?", "আমি কি পরামর্শক হিসেবে যুক্ত হতে পারি?",
     "Yes. Register on the expert roster page with your CV.", "হ্যাঁ। সিভিসহ বিশেষজ্ঞ তালিকার পাতায় নিবন্ধন করুন।"),
    ("Do you take online donations?", "অনলাইনে অনুদান নেওয়া হয়?",
     "Not yet. Campaign pages record pledges only, and we contact you.",
     "এখনো নয়। ক্যাম্পেইন পাতায় শুধু অঙ্গীকার নথিভুক্ত হয়, এরপর আমরা যোগাযোগ করি।"),
]


def seed():
    app = create_app()
    with app.app_context():
        if not db.one("SELECT id FROM users WHERE role = 'super_admin'"):
            email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
            password = os.environ.get("ADMIN_PASSWORD", "")
            if not email:
                sys.exit("Set ADMIN_EMAIL (and ADMIN_PASSWORD) to create the Super admin.")
            generated = not auth.valid_password(password)
            if generated:
                password = secrets.token_urlsafe(14)
            db.insert("users", {"email": email, "name": "Super admin", "role": "super_admin", "is_active": 1,
                                "password_hash": auth.hash_password(password)})
            print(f"Super admin created: {email}")
            if generated:
                print(f"Generated password (shown once, change it after sign-in): {password}")

        for key, label, value, value_bn in SETTINGS:
            if not db.one("SELECT id FROM settings WHERE key = %s", [key]):
                db.insert("settings", {"key": key, "label": label, "value": value, "value_bn": value_bn})

        # Every interface text, so staff can change the English or the Bangla in the admin panel
        have = {r["key"] for r in db.query("SELECT key FROM texts")}
        for key, bangla in i18n.BN.items():
            if key not in have:
                db.insert("texts", {"key": key, "en": key, "bn": bangla})

        for slug, title, title_bn, body, body_bn in PAGES:
            if not db.by_slug("pages", slug):
                db.insert("pages", {"slug": slug, "title": title, "title_bn": title_bn, "body": body, "body_bn": body_bn})

        if not db.one("SELECT id FROM services"):
            for i, (area, title, title_bn, summary, summary_bn, body, body_bn) in enumerate(SERVICES):
                slug = "-".join(title.lower().replace(",", "").split())[:80]
                db.insert("services", {"slug": slug, "area": area, "title": title, "title_bn": title_bn, "summary": summary,
                                       "summary_bn": summary_bn, "body": body, "body_bn": body_bn, "sort": i, "published": 1})

        if not db.one("SELECT id FROM projects"):
            for (title, title_bn, kind, status, sector, district, district_bn, lat, lng, progress, people, ha, funder, funder_bn) in PROJECTS:
                pid = db.insert("projects", {
                    "slug": "-".join(title.replace("[Sample] ", "sample ").lower().split()), "title": title, "title_bn": title_bn,
                    "type": kind, "status": status, "sector": sector, "district": district, "district_bn": district_bn,
                    "lat": lat, "lng": lng, "progress": progress, "people_reached": people, "hectares": ha,
                    "start_date": days(-120), "end_date": days(240), "funder": funder, "funder_bn": funder_bn,
                    "summary": "Placeholder project to show how a project page looks. Replace with a real project.",
                    "summary_bn": "প্রকল্পের পাতা কেমন দেখায় তা বোঝাতে নমুনা প্রকল্প। আসল প্রকল্প দিয়ে বদলে নিন।",
                    "body": "## Goal\n\nDescribe the problem and the change this project makes.\n\n## Approach\n\nList the main activities.\n\n## Results\n\nAdd numbers as they come in.",
                    "body_bn": "## লক্ষ্য\n\nসমস্যাটি এবং এই প্রকল্প কী পরিবর্তন আনবে তা লিখুন।\n\n## কর্মপদ্ধতি\n\nপ্রধান কার্যক্রমগুলো লিখুন।\n\n## ফলাফল\n\nফলাফল আসার সঙ্গে সঙ্গে সংখ্যা যোগ করুন।",
                    "published": 1,
                })
                db.insert("project_updates", {"project_id": pid, "title": "[Sample] First field visit", "title_bn": "[নমুনা] প্রথম মাঠ পরিদর্শন",
                                              "body": "Short update with what was done and what comes next.",
                                              "body_bn": "কী করা হয়েছে এবং এরপর কী হবে, তার সংক্ষিপ্ত বিবরণ।"})

        if not db.one("SELECT id FROM publications"):
            db.insert("publications", {
                "slug": "sample-water-saving-irrigation-brief", "title": "[Sample] Water-saving irrigation: a field brief",
                "title_bn": "[নমুনা] পানি সাশ্রয়ী সেচ: মাঠ পর্যায়ের সংক্ষিপ্ত প্রতিবেদন",
                "authors": "Onoboddo research wing", "authors_bn": "অনবদ্য গবেষণা শাখা", "year": D.year, "theme": "agriculture", "kind": "brief",
                "abstract": "Placeholder publication. Replace with a real report and link its PDF.",
                "abstract_bn": "নমুনা প্রকাশনা। আসল প্রতিবেদন দিয়ে বদলে নিন এবং পিডিএফের লিংক যোগ করুন।", "downloads": 0, "published": 1})

        if not db.one("SELECT id FROM funding_calls"):
            db.insert("funding_calls", {
                "title": "[Sample] Climate-resilient agriculture grant", "title_bn": "[নমুনা] জলবায়ু-সহনশীল কৃষি অনুদান",
                "donor": "Example donor", "donor_bn": "উদাহরণ দাতা সংস্থা", "sector": "agriculture",
                "amount": "Up to USD 300,000", "amount_bn": "সর্বোচ্চ ৩,০০,০০০ মার্কিন ডলার", "deadline": days(45),
                "eligibility": "Registered organisations in Bangladesh.", "eligibility_bn": "বাংলাদেশে নিবন্ধিত প্রতিষ্ঠান।",
                "summary": "Placeholder call to show the layout.", "summary_bn": "বিন্যাস বোঝাতে নমুনা আহ্বান।",
                "visibility": "public", "stage": "new"})
            db.insert("funding_calls", {
                "title": "[Sample] Anticipatory action innovation fund", "title_bn": "[নমুনা] আগাম পদক্ষেপ উদ্ভাবন তহবিল",
                "donor": "Example foundation", "donor_bn": "উদাহরণ ফাউন্ডেশন", "sector": "disaster",
                "amount": "EUR 50,000 to 150,000", "amount_bn": "৫০,০০০ থেকে ১,৫০,০০০ ইউরো", "deadline": days(70),
                "eligibility": "Consortia with a local lead.", "eligibility_bn": "স্থানীয় নেতৃত্বাধীন কনসোর্টিয়াম।",
                "summary": "Visible to signed-in members only.", "summary_bn": "শুধু সাইন ইন করা সদস্যরা দেখতে পান।",
                "visibility": "members", "stage": "go"})

        if not db.one("SELECT id FROM campaigns"):
            db.insert("campaigns", {
                "slug": "sample-community-seed-bank", "title": "[Sample] Community seed bank", "title_bn": "[নমুনা] কমিউনিটি বীজ ব্যাংক",
                "goal_amount": 500000, "raised_amount": 120000, "status": "open", "published": 1,
                "summary": "Placeholder campaign. Pledges are recorded; no payment is taken.",
                "summary_bn": "নমুনা ক্যাম্পেইন। শুধু অঙ্গীকার নথিভুক্ত হয়; কোনো অর্থ নেওয়া হয় না।",
                "body": "## What the money does\n\n- Storage room and equipment\n- First seed stock\n- Training for the management committee",
                "body_bn": "## এই অর্থ দিয়ে যা হবে\n\n- সংরক্ষণ কক্ষ ও সরঞ্জাম\n- প্রথম দফার বীজ মজুত\n- ব্যবস্থাপনা কমিটির প্রশিক্ষণ"})

        if not db.one("SELECT id FROM posts"):
            db.insert("posts", {
                "slug": "sample-why-design-and-build-together", "title": "[Sample] Why design and build should sit together",
                "title_bn": "[নমুনা] নকশা ও বাস্তবায়ন কেন একসঙ্গে থাকা দরকার", "kind": "insight",
                "author": "Onoboddo", "author_bn": "অনবদ্য", "published_at": D.isoformat(), "published": 1,
                "summary": "Placeholder article showing the insight layout.", "summary_bn": "বিশ্লেষণ পাতার বিন্যাস বোঝাতে নমুনা লেখা।",
                "body": "Studies often end as reports on a shelf. When the same team designs and builds, the design gets tested by reality.\n\nReplace this with your first article.",
                "body_bn": "অনেক সমীক্ষাই শেষ পর্যন্ত তাকে তোলা প্রতিবেদন হয়ে থাকে। একই দল নকশা ও বাস্তবায়ন করলে নকশাটি বাস্তবতার পরীক্ষায় পড়ে।\n\nএই লেখাটি বদলে আপনাদের প্রথম লেখা দিন।"})

        if not db.one("SELECT id FROM events"):
            db.insert("events", {
                "slug": "sample-webinar-ai-for-ngos", "title": "[Sample] Webinar: practical AI for NGOs",
                "title_bn": "[নমুনা] ওয়েবিনার: এনজিওর কাজে এআইয়ের ব্যবহার", "date": days(30), "place": "Online", "place_bn": "অনলাইন",
                "summary": "Placeholder event with a working registration form.", "summary_bn": "নিবন্ধন ফর্মসহ নমুনা ইভেন্ট।",
                "body": "Agenda and speakers go here.", "body_bn": "এখানে আলোচ্যসূচি ও বক্তাদের নাম থাকবে।", "published": 1})

        if not db.one("SELECT id FROM jobs"):
            db.insert("jobs", {
                "slug": "sample-call-for-field-enumerators", "title": "[Sample] Call for field enumerators",
                "title_bn": "[নমুনা] মাঠ পর্যায়ের তথ্য সংগ্রহকারী আহ্বান", "kind": "consultant", "deadline": days(21), "published": 1,
                "body": "## Role\n\nData collection for a baseline study.\n\n## Requirements\n\n- Experience with mobile data collection\n- Fluent Bangla",
                "body_bn": "## দায়িত্ব\n\nভিত্তি জরিপের জন্য তথ্য সংগ্রহ।\n\n## যোগ্যতা\n\n- মোবাইলে তথ্য সংগ্রহের অভিজ্ঞতা\n- বাংলায় সাবলীল"})

        if not db.one("SELECT id FROM faqs"):
            for i, (q, q_bn, a, a_bn) in enumerate(FAQS):
                db.insert("faqs", {"question": q, "question_bn": q_bn, "answer": a, "answer_bn": a_bn, "sort": i})
        db.conn().commit()
    print("Seed complete.")


if __name__ == "__main__":
    seed()

"""English and Bangla.

- Interface words: written in English in the templates as t('...'). The BN
  table below gives the Bangla. Staff can override either language for any
  text in the admin panel (Site > Interface text); overrides win.
- Content: every public text field has a twin ending in _bn (see schema.py).
- Numbers and dates are shown in Bangla digits and month names in Bangla mode.
"""
import datetime

from flask import g, has_request_context

BN = {
    # brand and navigation
    "Onoboddo": "অনবদ্য", "Home": "হোম", "About": "আমাদের কথা", "Services": "সেবা", "Projects": "প্রকল্প", "Project": "প্রকল্প",
    "Research": "গবেষণা", "Funding": "অর্থায়ন", "Insights": "বিশ্লেষণ", "Contact": "যোগাযোগ", "Team": "আমাদের টিম",
    "Events": "ইভেন্ট", "Careers": "ক্যারিয়ার", "FAQ": "সাধারণ জিজ্ঞাসা", "Search": "খুঁজুন", "Sign in": "সাইন ইন",
    "Sign out": "সাইন আউট", "Sign up": "নিবন্ধন করুন", "My account": "আমার অ্যাকাউন্ট", "Admin": "অ্যাডমিন",
    "Menu": "মেনু", "Main menu": "প্রধান মেনু", "Language": "ভাষা", "Skip to content": "মূল অংশে যান", "Close": "বন্ধ করুন",
    "Privacy": "গোপনীয়তা নীতি", "Terms": "শর্তাবলি", "Safeguarding": "সুরক্ষা নীতি", "Complaints": "অভিযোগ ও মতামত",
    "Request a proposal": "প্রস্তাব চেয়ে পাঠান", "Join the expert roster": "বিশেষজ্ঞ তালিকায় যোগ দিন",
    "Track a request": "অনুরোধের অবস্থা দেখুন", "Find the right service": "সঠিক সেবা খুঁজুন",
    "Read more": "আরও পড়ুন", "View all": "সব দেখুন", "Send": "পাঠান", "Submit": "জমা দিন", "All": "সব", "Filter": "বাছাই করুন",
    "Get our newsletter": "আমাদের নিউজলেটার নিন", "Subscribe": "সাবস্ক্রাইব",
    "Sample content: items marked [Sample] are placeholders to replace before launch.":
        "নমুনা কনটেন্ট: [নমুনা] চিহ্নিত লেখাগুলো সাইট চালুর আগে বদলে নিতে হবে।",
    # areas
    "Agriculture": "কৃষি", "Technology and AI": "প্রযুক্তি ও এআই", "Disaster management": "দুর্যোগ ব্যবস্থাপনা",
    "Implementation": "বাস্তবায়ন", "Training": "প্রশিক্ষণ",
    # home
    "From consultancy to implementation": "পরামর্শ থেকে বাস্তবায়ন", "Our three strengths": "আমাদের তিন শক্তি",
    "Fields, a river village and a warning tower: the three areas where Onoboddo works":
        "ফসলের মাঠ, নদীপাড়ের গ্রাম ও সতর্কতা টাওয়ার: অনবদ্যের তিন কাজের ক্ষেত্র",
    "Districts": "জেলা", "People reached": "উপকারভোগী মানুষ", "Our services": "আমাদের সেবা",
    "Featured projects": "নির্বাচিত প্রকল্প", "Latest insights": "সাম্প্রতিক বিশ্লেষণ", "How we work": "আমরা যেভাবে কাজ করি",
    "Study": "সমীক্ষা", "Assessment, feasibility and research": "মূল্যায়ন, সম্ভাব্যতা যাচাই ও গবেষণা",
    "Design": "নকশা", "Technical design, budget and proposal": "কারিগরি নকশা, বাজেট ও প্রস্তাবনা",
    "Fund": "অর্থায়ন", "Own funds, clients, donors and partners": "নিজস্ব তহবিল, ক্লায়েন্ট, দাতা ও সহযোগী",
    "Build": "বাস্তবায়ন", "Implementation and supervision": "মাঠে বাস্তবায়ন ও তদারকি",
    "Learn": "শিখন", "Monitoring, evaluation and publication": "পরিবীক্ষণ, মূল্যায়ন ও প্রকাশনা",
    "Partners and donors": "সহযোগী ও দাতা",
    "Have a problem in agriculture, technology or disaster management?": "কৃষি, প্রযুক্তি বা দুর্যোগ ব্যবস্থাপনায় কোনো সমস্যার সমাধান খুঁজছেন?",
    # services
    "Advice, design and delivery in three fields we know deeply, with training and full implementation when you need it.":
        "যে তিন ক্ষেত্র আমরা গভীরভাবে জানি, সেখানে পরামর্শ, নকশা ও বাস্তবায়ন; প্রয়োজনে প্রশিক্ষণ ও পূর্ণাঙ্গ বাস্তবায়নসহ।",
    "Need this service?": "এই সেবাটি দরকার?",
    "Tell us the problem, the place and the deadline. We reply with an approach and a cost.":
        "সমস্যা, স্থান ও সময়সীমা জানান। আমরা কর্মপদ্ধতি ও খরচসহ উত্তর দেব।",
    "Related projects": "সংশ্লিষ্ট প্রকল্প",
    "Describe your problem in your own words. We match it to our services.": "নিজের ভাষায় সমস্যাটি লিখুন। আমরা উপযুক্ত সেবা খুঁজে দেব।",
    "What do you need help with?": "কোন বিষয়ে সহায়তা দরকার?",
    "Example: our farmers lose crops to flash floods and we want an early warning system.":
        "উদাহরণ: আকস্মিক বন্যায় আমাদের কৃষকদের ফসল নষ্ট হয়, আমরা আগাম সতর্কতা ব্যবস্থা চাই।",
    "Service area": "সেবার ক্ষেত্র", "Suggested services": "প্রস্তাবিত সেবা", "No close match.": "কাছাকাছি কোনো সেবা পাওয়া যায়নি।",
    "Send us the request and a person will read it.": "অনুরোধটি পাঠিয়ে দিন, আমাদের একজন সেটি পড়বেন।",
    # projects
    "Own-funded, client-funded and donor-funded work, with where it is and how far it has come.":
        "নিজস্ব, ক্লায়েন্ট ও দাতা অর্থায়নের কাজ: কোথায় হচ্ছে এবং কতদূর এগিয়েছে।",
    "Type": "ধরন", "Status": "অবস্থা", "Sector": "খাত", "District": "জেলা", "Map of project locations": "প্রকল্প এলাকার মানচিত্র",
    "No projects match these filters.": "এই বাছাইয়ে কোনো প্রকল্প পাওয়া যায়নি।",
    "Own-funded": "নিজস্ব অর্থায়ন", "Client-funded": "ক্লায়েন্টের অর্থায়ন", "Donor-funded": "দাতা অর্থায়ন", "Crowdfunded": "গণ-অর্থায়ন",
    "Pipeline": "প্রস্তুতি পর্যায়ে", "Ongoing": "চলমান", "Completed": "সম্পন্ন",
    "Updates": "হালনাগাদ", "At a glance": "এক নজরে", "Funded by": "অর্থায়নে", "Period": "মেয়াদ", "Area covered": "আওতাভুক্ত জমি",
    "hectares": "হেক্টর", "Progress": "অগ্রগতি",
    # research
    "Research wing": "গবেষণা শাখা",
    "Studies, publications and data from our work in agriculture, technology and disaster management.":
        "কৃষি, প্রযুক্তি ও দুর্যোগ ব্যবস্থাপনায় আমাদের কাজ থেকে পাওয়া সমীক্ষা, প্রকাশনা ও তথ্য।",
    "Title, author or topic": "শিরোনাম, লেখক বা বিষয়", "Theme": "বিষয়", "Publications": "প্রকাশনা",
    "No publications match.": "কোনো প্রকাশনা পাওয়া যায়নি।", "Work with our research wing": "আমাদের গবেষণা শাখার সঙ্গে কাজ করুন",
    "Universities, institutes and students can propose joint studies, data sharing and internships.":
        "বিশ্ববিদ্যালয়, গবেষণা প্রতিষ্ঠান ও শিক্ষার্থীরা যৌথ গবেষণা, তথ্য বিনিময় ও ইন্টার্নশিপের প্রস্তাব দিতে পারেন।",
    "Download": "ডাউনলোড", "downloads": "বার ডাউনলোড", "Cite this": "উদ্ধৃতির নিয়ম", "Dhaka": "ঢাকা",
    "Report": "প্রতিবেদন", "Paper": "গবেষণাপত্র", "Policy brief": "নীতি-সংক্ষেপ", "Dataset": "ডেটাসেট",
    # funding
    "Funding hub": "অর্থায়ন কেন্দ্র",
    "Open funding calls we track, projects seeking support, and the partners we work with.":
        "চলমান অর্থায়নের আহ্বান, সহায়তা প্রত্যাশী প্রকল্প এবং আমাদের সহযোগীরা।",
    "Funding opportunities": "অর্থায়নের সুযোগ", "Call": "আহ্বান", "Donor": "দাতা", "Amount": "পরিমাণ", "Deadline": "শেষ তারিখ",
    "Open call": "আহ্বানটি দেখুন", "No open calls listed right now.": "এই মুহূর্তে কোনো চলমান আহ্বান নেই।",
    "Members see {n} more calls.": "সদস্যরা আরও {n}টি আহ্বান দেখতে পান।",
    "Public": "সবার জন্য", "Members only": "শুধু সদস্যদের জন্য", "Staff only": "শুধু কর্মীদের জন্য",
    "Campaigns": "ক্যাম্পেইন", "Campaign": "ক্যাম্পেইন", "{raised} raised of {goal}": "{goal} লক্ষ্যের মধ্যে {raised} সংগৃহীত",
    "raised of {goal} goal": "সংগৃহীত; লক্ষ্য {goal}", "No open campaigns at the moment.": "এই মুহূর্তে কোনো ক্যাম্পেইন চালু নেই।",
    "To be announced.": "শিগগিরই জানানো হবে।", "Partner with Onoboddo": "অনবদ্যের সহযোগী হোন",
    "Donors, lead firms and organisations forming a consortium can ask for our profile and due-diligence documents.":
        "দাতা সংস্থা, লিড ফার্ম ও কনসোর্টিয়াম গঠনে আগ্রহী প্রতিষ্ঠান আমাদের প্রোফাইল ও প্রয়োজনীয় নথি চাইতে পারেন।",
    "Pledge your support": "সহায়তার অঙ্গীকার করুন",
    "This form records your interest only. No payment is taken on this site yet; we will contact you.":
        "এই ফর্মে শুধু আপনার আগ্রহ নথিভুক্ত হয়। সাইটে এখনো কোনো অর্থ নেওয়া হয় না; আমরা আপনার সঙ্গে যোগাযোগ করব।",
    "Amount you may give (Tk)": "সম্ভাব্য সহায়তার পরিমাণ (টাকা)",
    # insights, events, careers
    "Analysis and news from our work.": "আমাদের কাজ থেকে বিশ্লেষণ ও খবর।", "Insight": "বিশ্লেষণ", "News": "খবর",
    "Nothing published yet.": "এখনো কিছু প্রকাশিত হয়নি।", "By": "লিখেছেন", "Share": "শেয়ার করুন",
    "Seminars, webinars, trainings and field days.": "সেমিনার, ওয়েবিনার, প্রশিক্ষণ ও মাঠ দিবস।", "Past": "শেষ হয়েছে",
    "No events listed yet.": "এখনো কোনো ইভেন্ট নেই।", "This event has passed.": "ইভেন্টটি শেষ হয়ে গেছে।", "Register": "নিবন্ধন করুন",
    "Careers and notices": "ক্যারিয়ার ও বিজ্ঞপ্তি", "Jobs, internships, calls for experts and tenders.": "চাকরি, ইন্টার্নশিপ, বিশেষজ্ঞ আহ্বান ও দরপত্র।",
    "Closed": "বন্ধ", "No open positions right now.": "এই মুহূর্তে কোনো পদ খালি নেই।",
    "Consultants, engineers, researchers and enumerators can register once and be considered for assignments.":
        "পরামর্শক, প্রকৌশলী, গবেষক ও তথ্য সংগ্রহকারীরা একবার নিবন্ধন করলেই কাজের জন্য বিবেচিত হবেন।",
    "Applications are closed.": "আবেদনের সময় শেষ।", "Apply": "আবেদন করুন", "Cover note": "সংক্ষিপ্ত পরিচিতি",
    "Job": "চাকরি", "Internship": "ইন্টার্নশিপ", "Call for experts": "বিশেষজ্ঞ আহ্বান", "Tender or notice": "দরপত্র বা বিজ্ঞপ্তি",
    # forms
    "Name": "নাম", "Email": "ইমেইল", "Phone": "ফোন", "Organisation": "প্রতিষ্ঠান", "Message": "বার্তা", "Password": "পাসওয়ার্ড",
    "CV (PDF or Word, up to 5 MB)": "সিভি (পিডিএফ বা ওয়ার্ড, সর্বোচ্চ ৫ এমবি)",
    "I agree that Onoboddo may store these details to respond to me, as described in the privacy policy.":
        "গোপনীয়তা নীতি অনুযায়ী, উত্তর দেওয়ার জন্য অনবদ্য আমার এই তথ্য সংরক্ষণ করতে পারবে; আমি এতে সম্মত।",
    "Register once. We contact roster members first when an assignment matches.":
        "একবার নিবন্ধন করুন। উপযুক্ত কাজ এলে তালিকার সদস্যদের সঙ্গেই আমরা আগে যোগাযোগ করি।",
    "Home district": "নিজ জেলা", "Main sector": "প্রধান খাত", "Years of experience": "অভিজ্ঞতা (বছর)",
    "Expected daily rate (Tk)": "প্রত্যাশিত দৈনিক সম্মানী (টাকা)", "Skills and past assignments": "দক্ষতা ও আগের কাজ",
    "Three short steps. You get a tracking number to follow the request.": "তিনটি ছোট ধাপ। অনুরোধ অনুসরণের জন্য একটি ট্র্যাকিং নম্বর পাবেন।",
    "About you": "আপনার পরিচয়", "What you need": "আপনার প্রয়োজন", "Location (district)": "স্থান (জেলা)",
    "Describe the problem and the result you want": "সমস্যা এবং প্রত্যাশিত ফলাফল লিখুন", "Budget and timing": "বাজেট ও সময়",
    "Budget range (optional)": "বাজেটের সীমা (ঐচ্ছিক)", "Deadline for our proposal": "আমাদের প্রস্তাব জমার শেষ তারিখ",
    "Terms of reference or other file (PDF or Word, up to 5 MB)": "কার্যপরিধি বা অন্য ফাইল (পিডিএফ বা ওয়ার্ড, সর্বোচ্চ ৫ এমবি)",
    "Request received": "অনুরোধ পাওয়া গেছে",
    "Thank you. A person will read it and reply to {email}.": "ধন্যবাদ। আমাদের একজন এটি পড়ে {email} ঠিকানায় উত্তর দেবেন।",
    "Your tracking number:": "আপনার ট্র্যাকিং নম্বর:", "Keep this number. You can check the status any time.": "নম্বরটি রেখে দিন। যেকোনো সময় অবস্থা দেখতে পারবেন।",
    "Enter the tracking number and the email you used.": "ট্র্যাকিং নম্বর ও ব্যবহৃত ইমেইল লিখুন।", "Tracking number": "ট্র্যাকিং নম্বর",
    "No request found for this number and email.": "এই নম্বর ও ইমেইলে কোনো অনুরোধ পাওয়া যায়নি।",
    "New": "নতুন", "Contacted": "যোগাযোগ হয়েছে", "Proposal sent": "প্রস্তাব পাঠানো হয়েছে", "Won": "চূড়ান্ত হয়েছে", "Lost": "বাতিল",
    "Write, call or message us. For a costed offer, use the proposal request.": "লিখুন, ফোন করুন বা বার্তা পাঠান। খরচসহ প্রস্তাব পেতে প্রস্তাবের অনুরোধ ফর্ম ব্যবহার করুন।",
    "Subject": "বিষয়", "General question": "সাধারণ প্রশ্ন", "Partnership or funding": "অংশীদারত্ব বা অর্থায়ন",
    "Chat on WhatsApp": "হোয়াটসঅ্যাপে কথা বলুন", "Office": "অফিস", "Office hours": "অফিস সময়",
    "Nothing found.": "কিছু পাওয়া যায়নি।", "No questions yet.": "এখনো কোনো প্রশ্ন নেই।",
    "Pages": "পাতা", "Insights and news": "বিশ্লেষণ ও খবর",
    # accounts
    "No account?": "অ্যাকাউন্ট নেই?", "Already a member?": "আগেই সদস্য হয়েছেন?", "At least 10 characters.": "কমপক্ষে ১০ অক্ষর।",
    "Members see more funding calls and can follow their requests and registrations.":
        "সদস্যরা বেশি অর্থায়নের আহ্বান দেখতে পান এবং নিজের অনুরোধ ও নিবন্ধন অনুসরণ করতে পারেন।",
    "My requests": "আমার অনুরোধ", "No requests yet.": "এখনো কোনো অনুরোধ নেই।", "Expert roster": "বিশেষজ্ঞ তালিকা",
    "Profile status": "প্রোফাইলের অবস্থা", "You are not on the roster.": "আপনি এখনো তালিকায় নেই।", "My events": "আমার ইভেন্ট",
    "No registrations.": "কোনো নিবন্ধন নেই।", "My pledges": "আমার অঙ্গীকার", "No pledges.": "কোনো অঙ্গীকার নেই।",
    "Vetted": "যাচাইকৃত", "Inactive": "নিষ্ক্রিয়",
    # assistant
    "Ask Onoboddo": "অনবদ্যকে জিজ্ঞাসা করুন", "Type your question": "আপনার প্রশ্ন লিখুন",
    "I answer from what is published on this site. Ask about our services, projects or how to work with us.":
        "আমি এই সাইটে প্রকাশিত তথ্য থেকে উত্তর দিই। আমাদের সেবা, প্রকল্প বা একসঙ্গে কাজ করার উপায় নিয়ে জিজ্ঞাসা করুন।",
    "AI assistant. Answers may be incomplete; for decisions, contact us.": "এআই সহকারী। উত্তর অসম্পূর্ণ হতে পারে; সিদ্ধান্তের জন্য আমাদের সঙ্গে যোগাযোগ করুন।",
    "Sorry, the assistant is not available right now.": "দুঃখিত, সহকারী এই মুহূর্তে চালু নেই।",
    "Please type a question.": "একটি প্রশ্ন লিখুন।",
    "You have reached the daily limit for the assistant. Please use the contact page.": "আজকের জন্য সহকারীর সীমা শেষ। অনুগ্রহ করে যোগাযোগ পাতা ব্যবহার করুন।",
    "I could not find this on our site. Please use the contact page and a person will reply.":
        "এ বিষয়ে আমাদের সাইটে তথ্য পাইনি। যোগাযোগ পাতা ব্যবহার করুন, আমাদের একজন উত্তর দেবেন।",
    "Here is what I found on our site:": "আমাদের সাইটে যা পেয়েছি:",
    # messages
    "Application received. Thank you.": "আবেদন পাওয়া গেছে। ধন্যবাদ।", "Email or password is not correct.": "ইমেইল বা পাসওয়ার্ড সঠিক নয়।",
    "Give your name, a valid email and a password of at least 10 characters.": "নাম, সঠিক ইমেইল এবং কমপক্ষে ১০ অক্ষরের পাসওয়ার্ড দিন।",
    "Message received. We will reply soon.": "বার্তা পাওয়া গেছে। শিগগিরই উত্তর দেব।",
    "Name, email and consent are required.": "নাম, ইমেইল ও সম্মতি আবশ্যক।", "Name, email and message are required.": "নাম, ইমেইল ও বার্তা আবশ্যক।",
    "Name, email, a short description and consent are required.": "নাম, ইমেইল, সংক্ষিপ্ত বিবরণ ও সম্মতি আবশ্যক।",
    "Please enter a valid email.": "সঠিক ইমেইল লিখুন।", "Please give your name and email.": "নাম ও ইমেইল লিখুন।",
    "Subscribed. Thank you.": "সাবস্ক্রাইব হয়েছে। ধন্যবাদ।",
    "Thank you. We have recorded your pledge and will contact you. No payment has been taken.":
        "ধন্যবাদ। আপনার অঙ্গীকার নথিভুক্ত হয়েছে, আমরা যোগাযোগ করব। কোনো অর্থ নেওয়া হয়নি।",
    "Thank you. Your profile is in our roster for review.": "ধন্যবাদ। আপনার প্রোফাইল পর্যালোচনার জন্য তালিকায় যুক্ত হয়েছে।",
    "This email already has an account. Please sign in.": "এই ইমেইলে আগেই অ্যাকাউন্ট আছে। সাইন ইন করুন।",
    "Too many attempts. Please wait ten minutes.": "অনেকবার চেষ্টা হয়েছে। দশ মিনিট পর আবার চেষ্টা করুন।",
    "Welcome to Onoboddo.": "অনবদ্যে স্বাগতম।", "You are registered. We will email the details.": "নিবন্ধন সম্পন্ন। বিস্তারিত ইমেইলে পাঠানো হবে।",
    "Please sign in first.": "আগে সাইন ইন করুন।", "Please upload a PDF or Word file.": "পিডিএফ বা ওয়ার্ড ফাইল আপলোড করুন।",
    "The file could not be stored. Please try again or send it by email.": "ফাইলটি সংরক্ষণ করা যায়নি। আবার চেষ্টা করুন অথবা ইমেইলে পাঠান।",
    "Error": "ত্রুটি", "The form could not be accepted. Please reload and try again.": "ফর্মটি গ্রহণ করা যায়নি। পাতাটি আবার খুলে চেষ্টা করুন।",
    "You do not have access to this page.": "এই পাতায় আপনার প্রবেশাধিকার নেই।", "This page does not exist.": "এই পাতাটি নেই।",
    "The file is too large.": "ফাইলটি খুব বড়।", "Something went wrong on our side.": "আমাদের দিকে একটি সমস্যা হয়েছে।",
}

MONTHS_BN = ["জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে", "জুন", "জুলাই", "আগস্ট", "সেপ্টেম্বর", "অক্টোবর", "নভেম্বর", "ডিসেম্বর"]
DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def lang():
    return g.get("lang", "en") if has_request_context() else "en"


def _overrides():
    """Texts edited by staff in the admin panel: {original: (english, bangla)}."""
    if not has_request_context():
        return {}
    if "texts" not in g:
        try:
            import db

            g.texts = {r["key"]: (r["en"], r["bn"]) for r in db.query("SELECT key, en, bn FROM texts")}
        except Exception:
            g.texts = {}
    return g.texts


def t(text, **values):
    """Translate interface text into the visitor's language."""
    if not text:
        return ""
    custom = _overrides().get(text)
    if lang() == "bn":
        out = (custom and custom[1]) or BN.get(text, text)
    else:
        out = (custom and custom[0]) or text
    return out.format(**values) if values else out


def pick(row, field, language=None):
    """Return the Bangla version of a content field when it exists."""
    if not row:
        return ""
    if (language or lang()) == "bn" and row.get(field + "_bn"):
        return row[field + "_bn"]
    return row.get(field) or ""


def digits(value):
    """Bangla digits in Bangla mode."""
    text = "" if value is None else str(value)
    return text.translate(DIGITS) if lang() == "bn" else text


def num(value):
    try:
        number = float(value)
    except (ValueError, TypeError):
        return ""
    text = f"{int(number):,}" if number == int(number) else f"{number:,.1f}"
    return digits(text)


def taka(value):
    amount = num(value)
    if not amount:
        return ""
    return f"{amount} টাকা" if lang() == "bn" else f"Tk {amount}"


def fmt_date(value):
    try:
        d = datetime.date.fromisoformat(str(value)[:10])
    except (ValueError, TypeError):
        return value or ""
    if lang() == "bn":
        return digits(f"{d.day} ") + MONTHS_BN[d.month - 1] + digits(f" {d.year}")
    return d.strftime("%d %b %Y")

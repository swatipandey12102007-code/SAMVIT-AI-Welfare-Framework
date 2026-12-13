import os
import re
import json
import uuid
import logging
from flask import Blueprint, request, jsonify, session, url_for
from database.db import query_db
from ai.groq_client import ask_ai, recommend_schemes, fallback_match_schemes

LOCALIZED_BUTTON_LABELS = {
    'hi': {
        'eligibility': 'पात्रता जांचें',
        'explore': 'सभी योजनाएं देखें',
        'checker': 'दस्तावेज़ चेकर',
        'apply': 'आधिकारिक पोर्टल पर आवेदन करें'
    },
    'mr': {
        'eligibility': 'पात्रता तपासा',
        'explore': 'सर्व योजना पहा',
        'checker': 'कागदपत्र तपासक',
        'apply': 'अधिकृत पोर्टलवर अर्ज करा'
    },
    'gu': {
        'eligibility': 'પાત્રતા તપાસો',
        'explore': 'બધી યોજનાઓ જુઓ',
        'checker': 'દસ્તાવેજ તપાસનાર',
        'apply': 'અધિકૃત પોર્ટલ પર અરજી કરો'
    },
    'bn': {
        'eligibility': 'যোগ্যতা যাচাই করুন',
        'explore': 'সমস্ত যোজনা দেখুন',
        'checker': 'নথি পরীক্ষক',
        'apply': 'অফিসিয়াল পোর্টালে আবেদন করুন'
    },
    'ta': {
        'eligibility': 'தகுதியை சரிபார்க்கவும்',
        'explore': 'அனைத்து திட்டங்களையும் காண்க',
        'checker': 'ஆவண சரிபார்ப்பாளர்',
        'apply': 'அதிகாரப்பூர்வ போர்ட்டலில் விண்ணப்பிக்கவும்'
    },
    'te': {
        'eligibility': 'అర్హతను తనిఖీ చేయండి',
        'explore': 'అన్ని పథకాలను చూడండి',
        'checker': 'పత్రాల తనిఖీ',
        'apply': 'అధికారిక పోర్టల్‌లో దరఖాస్తు చేసుకోండి'
    },
    'kn': {
        'eligibility': 'ಅರ್ಹತೆಯನ್ನು ಪರಿಶೀಲಿಸಿ',
        'explore': 'ಎಲ್ಲಾ ಯೋಜನೆಗಳನ್ನು ನೋಡಿ',
        'checker': 'ದಾಖಲೆ ಪರಿಶೀಲಕ',
        'apply': 'ಅಧಿಕೃತ ಪೋರ್ಟಲ್‌ನಲ್ಲಿ ಅರ್ಜಿ ಸಲ್ಲಿಸಿ'
    },
    'pa': {
        'eligibility': 'ਯੋਗਤਾ ਦੀ ਜਾਂਚ ਕਰੋ',
        'explore': 'ਸਾਰੀਆਂ ਯੋਜਨਾਵਾਂ ਦੇਖੋ',
        'checker': 'ਦਸਤਾਵੇਜ਼ ਜਾਂਚਕਰਤਾ',
        'apply': 'ਅਧਿਕਾਰਤ ਪੋਰਟਲ \'ਤੇ ਅਪਲਾਈ ਕਰੋ'
    },
    'en': {
        'eligibility': 'Check Eligibility',
        'explore': 'View All Schemes',
        'checker': 'Document Checker',
        'apply': 'Apply on Official Portal'
    }
}

LOCALIZED_QUICK_ACTIONS = {
    'en': ["🌾 Farmers & Agriculture", "🏥 Health & Ayushman", "🎓 Scholarships & Education", "♿ Divyangjan Welfare", "📋 Check Eligibility", "📄 Document Checker"],
    'hi': ["🌾 किसान और कृषि", "🏥 स्वास्थ्य और आयुष्मान", "🎓 छात्रवृत्ति और शिक्षा", "♿ दिव्यांगजन कल्याण", "📋 पात्रता जांचें", "📄 दस्तावेज़ चेकर"],
    'mr': ["🌾 शेतकरी आणि कृषी", "🏥 आरोग्य आणि आयुष्मान", "🎓 शिष्यवृत्ती आणि शिक्षण", "♿ दिव्यांगजन कल्याण", "📋 पात्रता तपासा", "📄 कागदपत्र तपासक"],
    'gu': ["🌾 ખેડૂત અને કૃષિ", "🏥 આરોગ્ય અને આયુષ્માન", "🎓 શિષ્યવૃત્તિ અને શિક્ષણ", "♿ દિવ્યાંગજન કલ્યાણ", "📋 પાત્રતા તપાસો", "📄 દસ્તાવેજ તપાસનાર"],
    'bn': ["🌾 কৃষক ও কৃষি", "🏥 স্বাস্থ্য ও আয়ুষ্মান", "🎓 বৃত্তি ও শিক্ষা", "♿ প্রতিবন্ধী কল্যাণ", "📋 योग्यता যাচাই", "📄 নথি পরীক্ষক"],
    'ta': ["🌾 விவசாயிகள் மற்றும் வேளாண்மை", "🏥 சுகாதாரம் மற்றும் ஆயுஷ்மான்", "🎓 கல்வி உதவித்தொகை", "♿ மாற்றுத்திறனாளிகள் நலம்", "📋 தகுதியை சரிபார்க்கவும்", "📄 ஆவண சரிபார்ப்பு"],
    'te': ["🌾 రైతులు & వ్యవసాయం", "🏥 ఆరోగ్యం & ఆయుష్మాన్", "🎓 ఉపకారవేతనాలు & విద్య", "♿ దివ్యాంగుల సంక్షేమం", "📋 అర్హతను తనిఖీ చేయండి", "📄 పత్రాల తనిఖీ"],
    'kn': ["🌾 ರೈತರು ಮತ್ತು ಕೃಷಿ", "🏥 ಆರೋಗ್ಯ ಮತ್ತು ಆಯುಷ್ಮಾನ್", "🎓 ವಿದ್ಯಾರ್ಥಿವೇತನ ಮತ್ತು ಶಿಕ್ಷಣ", "♿ ವಿಕಲಾಂಗರ ಕಲ್ಯಾಣ", "📋 ಅರ್ಹತೆಯನ್ನು ಪರಿಶೀಲಿಸಿ", "📄 ದಾಖಲೆ ಪರಿಶೀಲಕ"],
    'pa': ["🌾 ਕਿਸਾਨ ਅਤੇ ਖੇਤੀਬਾੜੀ", "🏥 ਸਿਹਤ ਅਤੇ ਆਯੁਸ਼ਮਾਨ", "🎓 ਵਜ਼ੀਫ਼ੇ ਅਤੇ ਸਿੱਖਿਆ", "♿ ਦਿਵਿਆਂਗਜਨ ਭਲਾਈ", "📋 ਯੋਗਤਾ ਜਾਂਚੋ", "📄 ਦਸਤਾਵੇਜ਼ ਜਾਂਚਕਰਤਾ"]
}
from rag.retriever import retrieve, get_by_id, get_by_category, load_schemes
from nlp.language_utils import guess_language_detailed, classify_category_hint, CATEGORY_STEMS
from nlp.dialogue import classify_intent, pick_named_scheme, scheme_facts_text

logger = logging.getLogger("samvit_chatbot")

chatbot_bp = Blueprint('chatbot', __name__)

CONVERSATIONS = {}
ELIGIBILITY_SESSIONS = {}

SUPPORTED_LANGS = ("en", "hi", "mr", "gu", "bn", "ta", "te", "kn", "ml", "pa", "ur")

UI_STRINGS = {
    "en": {
        "greeting": "Namaste! I'm SAMVIT, your explainable citizen welfare guide. Ask me about farmer, student, health, housing, or women's welfare schemes.",
        "no_match": "I couldn't find a matching welfare scheme yet. Could you tell me more about your situation (e.g. farmer, student, pregnant, elderly, housing, health)?",
        "eligibility_intro": "Let's check your eligibility for {name}. I'll ask a couple of quick questions — just answer Yes or No.",
        "eligibility_done_pass": "Good news! Based on your answers, you appear to meet the primary criteria for {name}. You can apply through SAMVIT Single Window Portal.",
        "eligibility_done_fail": "Based on your answers, you may not satisfy all current criteria for {name}. Please review the official eligibility criteria above.",
        "ask_yes_no": "Please reply with Yes or No.",
        "empty_message": "Please enter your question or tap the microphone to speak.",
        "server_error": "An internal error occurred. Please try again in a moment.",
        "stt_unavailable": "Speech-to-text service is currently not available. Please type your query.",
        "found_scheme_confirm": "It looks like {name} could be a great match for you — {summary} Would you like me to check whether you qualify? (yes/no)",
        "confirm_declined": "Understood! Tell me more about what you need, and I'll find the right welfare benefit for you.",
        "ask_which_scheme": "I found these potential matches: {options}. Which one would you like to explore?",
        "why_ineligible": "It is because your response did not satisfy this requirement for {name}: “{reason}”.",
        "why_eligible": "Because your profile matches the guidelines on record for {name}."
    },
    "hi": {
        "greeting": "नमस्ते! मैं संवित (SAMVIT) हूं, आपका सरकारी कल्याण मार्गदर्शक। मुझसे किसान, स्वास्थ्य, आवास, छात्रवृत्ति या महिला कल्याण योजनाओं के बारे में पूछें।",
        "no_match": "मुझे अभी कोई सटीक योजना नहीं मिली। कृपया अपनी स्थिति के बारे में थोड़ा और बताएं (जैसे किसान, छात्र, स्वास्थ्य, आवास या पेंशन)।",
        "eligibility_intro": "आइए {name} के लिए आपकी पात्रता जांचते हैं। बस 'हां' या 'ना' में उत्तर दें।",
        "eligibility_done_pass": "शुभ समाचार! आपके उत्तरों के अनुसार, आप {name} के बुनियादी पात्रता मानदंडों को पूरा करते हैं।",
        "eligibility_done_fail": "आपके उत्तरों के अनुसार, आप अभी {name} के सभी मानदंडों को पूरा नहीं करते हैं। कृपया आधिकारिक दिशा-निर्देश देखें।",
        "ask_yes_no": "कृपया हां या ना में उत्तर दें।",
        "empty_message": "कृपया अपना प्रश्न लिखें या बोलने के लिए माइक का उपयोग करें।",
        "server_error": "कुछ त्रुटि हुई। कृपया थोड़ी देर बाद पुनः प्रयास करें।",
        "stt_unavailable": "वॉइस सेवा अभी उपलब्ध नहीं है। कृपया टाइप करें।",
        "found_scheme_confirm": "लगता है {name} आपके लिए उपयुक्त योजना है — {summary} क्या आप चाहते हैं कि मैं आपकी पात्रता जांचूं? (हां/ना)",
        "confirm_declined": "कोई बात नहीं! अपनी आवश्यकता बताएं, मैं आपके लिए सही सरकारी योजना खोजूंगा।",
        "ask_which_scheme": "मुझे ये विकल्प मिले: {options}। आप किसके बारे में जानना चाहते हैं?",
        "why_ineligible": "क्योंकि आपका उत्तर {name} की इस आवश्यक शर्त से मेल नहीं खाता: “{reason}”。",
        "why_eligible": "क्योंकि आपका प्रोफ़ाइल {name} के सभी आधिकारिक मानदंडों को पूरा करता है।"
    },
    "mr": {
        "greeting": "नमस्कार! मी संवित (SAMVIT) आहे, तुमचा शासकीय कल्याणकारी योजना सहाय्यक. मला शेतकरी, आरोग्य, घरकुल, शिक्षण किंवा महिला योजनांबद्दल विचारा.",
        "no_match": "मला जुळणारी योजना सापडली नाही. कृपया तुमच्या परिस्थितीबद्दल अधिक सांगा (उदा. शेतकरी, विद्यार्थी, घरकुल, आजारपण किंवा पेन्शन).",
        "eligibility_intro": "चला {name} साठी तुमची पात्रता तपासूया. कृपया फक्त 'होय' किंवा 'नाही' असे उत्तर द्या.",
        "eligibility_done_pass": "आनंदाची बातमी! तुमच्या उत्तरांनुसार तुम्ही {name} च्या प्राथमिक अटी पूर्ण करत आहात.",
        "eligibility_done_fail": "तुमच्या उत्तरांनुसार तुम्ही सध्या {name} च्या सर्व अटी पूर्ण करत नाही आहात. कृपया अधिकृत निकष तपासा.",
        "ask_yes_no": "कृपया होय किंवा नाही असे उत्तर द्या.",
        "empty_message": "कृपया तुमचा प्रश्न टाईप करा किंवा बोलण्यासाठी माईक दाबा.",
        "server_error": "काहीतरी चूक झाली. कृपया काही वेळाने पुन्हा प्रयत्न करा.",
        "stt_unavailable": "आवाज सेवा सध्या उपलब्ध नाही. कृपया टाईप करा.",
        "found_scheme_confirm": "{name} ही योजना तुमच्यासाठी योग्य वाटत आहे — {summary} मी तुमची पात्रता तपासावी का? (होय/नाही)",
        "confirm_declined": "काही हरकत नाही! तुमच्या गरजेबद्दल अधिक सांगा, मी योग्य योजना शोधण्यात मदत करेन.",
        "ask_which_scheme": "मला हे पर्याय सापडले: {options}. तुम्हाला कोणती योजना हवी आहे?",
        "why_ineligible": "कारण तुमचे उत्तर {name} च्या या आवश्यक अटीशी जुळत नाही: “{reason}”.",
        "why_eligible": "कारण तुमचे उत्तर {name} च्या सर्व सरकारी नियमांशी जुळते."
    }
}

DEFAULT_GREETING = (
    "👋 **Namaste! I am the SAMVIT Citizen Welfare AI Advisor.**\n\n"
    "I can help you discover 30+ central & state welfare benefits, verify eligibility criteria, "
    "and check required documents in English, हिंदी, and मराठी.\n\n"
    "How can I assist you today?"
)

QUICK_ACTIONS = [
    {"label": "🔎 Find My Scheme", "action": "find_scheme"},
    {"label": "📋 Check Eligibility", "action": "check_eligibility"},
    {"label": "📄 Required Documents", "action": "required_docs"},
    {"label": "🌾 PM-KISAN (Farmers)", "action": "farmers"},
    {"label": "🏥 Ayushman Bharat", "action": "health"},
    {"label": "🛡️ Atal Pension", "action": "pension"}
]

TRY_ASKING_SUGGESTIONS = [
    "What schemes are available for farmers?",
    "How to get free hospital treatment under Ayushman Bharat?",
    "Scholarships for SC ST OBC students",
    "What documents are needed for PMAY housing?"
]


def _t(lang, key, **kwargs):
    bundle = UI_STRINGS.get(lang) or UI_STRINGS.get("en")
    pattern = bundle.get(key) or UI_STRINGS["en"].get(key, "")
    try:
        return pattern.format(**kwargs)
    except Exception:
        return pattern


def _is_yes(text):
    low = (text or "").strip().lower()
    return low in {"yes", "y", "haan", "ha", "haa", "ho", "hoy", "sahi", "true", "1", "हाँ", "होय", "हो"}


def _is_no(text):
    low = (text or "").strip().lower()
    return low in {"no", "n", "nahi", "nahin", "na", "false", "0", "नाही", "नहीं", "ना"}


def _scheme_card(scheme, lang):
    name = scheme["name"].get(lang) or scheme["name"].get("en")
    summary = scheme["summary"].get(lang) or scheme["summary"].get("en")
    official_url = scheme.get("official_url") or scheme.get("official_source")
    if not official_url or official_url.strip() in ['https://www.india.gov.in/', 'https://india.gov.in/']:
        sid = str(scheme.get("id") or scheme.get("code") or "").strip().lower()
        if sid in KB_SCHEMES_MAP:
            official_url = KB_SCHEMES_MAP[sid].get("official_source") or KB_SCHEMES_MAP[sid].get("official_url")
        elif sid in SCHEMES_MAP:
            official_url = SCHEMES_MAP[sid].get("official_url")
    return {
        "id": scheme["id"],
        "category": scheme.get("category"),
        "name": name,
        "summary": summary,
        "documents": scheme.get("documents", []),
        "official_source": official_url or "https://www.myscheme.gov.in/schemes",
        "official_url": official_url or "https://www.myscheme.gov.in/schemes",
    }


def _scheme_detail(scheme, lang):
    card = _scheme_card(scheme, lang)
    how = scheme.get("how_to_apply", {})
    card["how_to_apply"] = how.get(lang) or how.get("en", "")
    card["eligibility"] = scheme.get("eligibility", [])
    card["excluded"] = scheme.get("excluded", [])
    card["helpline"] = scheme.get("helpline", "1800-11-SAMVIT")
    return card


# --------------------------------------------------------------------------
# SAMVIT Floating Chatbot Widget Endpoints (/chatbot/query & /chatbot/reset)
# --------------------------------------------------------------------------

@chatbot_bp.route('/chatbot/reset', methods=['POST'])
def reset_chat():
    session.pop('chatbot_state', None)
    return jsonify({
        'reply': DEFAULT_GREETING,
        'quick_actions': QUICK_ACTIONS,
        'suggestions': TRY_ASKING_SUGGESTIONS,
        'options': [],
        'buttons': []
    })


GREETING_TOKENS = {
    'hi', 'hii', 'hiii', 'hello', 'hey', 'namaste', 'namaskar', 'pranam',
    'नमस्ते', 'नमस्कार', 'प्रणाम', 'kem cho', 'vanakkam', 'nomoshkar',
    'sasrikal', 'good morning', 'good evening', 'good afternoon',
    'how are you', 'kaise ho', 'kasa ahes', 'kasa ahat', 'kemon acho'
}

HELP_TOKENS = {
    'help', 'madad', 'sahayata', 'sahayya', 'features', 'what can you do',
    'who are you', 'what is samvit', 'tumi ki korte paro', 'tumhi kay karu shakta',
    'kya kar sakte ho', 'madath', 'guide me', 'tell me about samvit'
}

OFFTOPIC_TOKENS = {
    'cricket', 'weather', 'joke', 'poem', 'shayari', 'python', 'recipe',
    'movie', 'song', 'capital of', 'president of', 'prime minister of',
    'write code', 'write essay'
}


def detect_conversational_intent(msg: str) -> str:
    if not msg:
        return 'empty'
    low = msg.strip().lower()
    cleaned = re.sub(r'[^\w\s\u0900-\u097F]', '', low).strip()
    words = cleaned.split()

    if cleaned in GREETING_TOKENS or (words and words[0] in GREETING_TOKENS and len(words) <= 3):
        return 'greeting'

    if any(h in low for h in HELP_TOKENS):
        return 'help'

    if any(o in low for o in OFFTOPIC_TOKENS):
        return 'offtopic'

    return 'scheme_query'


def get_conversational_reply(intent: str, lang: str) -> dict:
    if intent == 'greeting':
        greetings = {
            'hi': "👋 **नमस्ते! मैं संवित (SAMVIT) हूँ, आपका बहुभाषी सरकारी कल्याण AI सलाहकार।**\n\nआज मैं आपकी क्या सहायता कर सकता हूँ? आप किसानों, स्वास्थ्य, आवास, छात्रवृत्ति, पेंशन, या दिव्यांगजन कल्याण योजनाओं के बारे में पूछ सकते हैं।",
            'mr': "👋 **नमस्कार! मी संवित (SAMVIT) आहे, तुमचा बहुभाषिक शासकीय कल्याणकारी AI सहाय्यक.**\n\nमी आज तुम्हाला कशी मदत करू शकतो? तुम्ही शेतकरी, आरोग्य, घरकुल, शिक्षण, पेन्शन, किंवा दिव्यांगजन कल्याण योजनांबद्दल विचारू शकता.",
            'gu': "👋 **નમસ્તે! હું સંવિત (SAMVIT) છું, આપનો બહુભાષી સરકારી કલ્યાણકારી AI સલાહકાર.**\n\nહું આજે આપની શું સહાય કરી શકું? આપ ખેડૂત, આરોગ્ય, આવાસ, શિષ્યવૃત્તિ, પેન્શન કે દિવ્યાંગજન કલ્યાણ યોજનાઓ વિશે પૂછી શકો છો.",
            'bn': "👋 **নমস্কার! আমি সংবিত (SAMVIT), আপনার বহুভাষিক সরকারি কল্যাণ এআই উপদেষ্টা।**\n\nআজ আপনাকে কীভাবে সাহায্য করতে পারি? আপনি কৃষক, স্বাস্থ্য, আবাসন, স্কলারশিপ, পেনশন বা প্রতিবন্ধী কল্যাণ যোজনা সম্পর্কে জানতে চাইতে পারেন।",
            'ta': "👋 **வணக்கம்! நான் சம்வித் (SAMVIT), உங்கள் பன்மொழி அரசு நலத்திட்ட AI ஆலோசகர்.**\n\nஇன்று உங்களுக்கு எவ்வாறு உதவ முடியும்? விவசாயிகள், சுகாதாரம், வீட்டுவசதி, கல்வி உதவித்தொகை, ஓய்வூதியம் அல்லது மாற்றுத்திறனாளிகள் நலத்திட்டங்கள் குறித்து கேட்கலாம்.",
            'te': "👋 **నమస్కారం! నేను సంవిత్ (SAMVIT), మీ బహుభాషా ప్రభుత్వ సంక్షేమ AI సలహాదారుని.**\n\nఈరోజు నేను మీకు ఎలా సహాయపడగలను? మీరు రైతులు, ఆరోగ్యం, గృహనిర్మాణం, స్కాలర్‌షిప్‌లు, పెన్షన్‌లు లేదా దివ్యాంగుల సంక్షేమ పథకాల గురించి అడగవచ్చు.",
            'kn': "👋 **ನಮಸ್ಕಾರ! ನಾನು ಸಂವಿತ್ (SAMVIT), ನಿಮ್ಮ ಬಹುಭಾಷಾ ಸರ್ಕಾರಿ ಕಲ್ಯಾಣ AI ಸಲಹೆಗಾರ.**\n\nಇಂದು ನಾನು ನಿಮಗೆ ಹೇಗೆ ಸಹಾಯ ಮಾಡಬಹುದು? ರೈತರು, ಆರೋಗ್ಯ, ವಸತಿ, ವಿದ್ಯಾರ್ಥಿವೇತನ, ಪಿಂಚಣಿ ಅಥವಾ ವಿಕಲಚೇತನರ ಕಲ್ಯಾಣ ಯೋಜನೆಗಳ ಬಗ್ಗೆ ನೀವು ಕೇಳಬಹುದು.",
            'pa': "👋 **ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ! ਮੈਂ ਸੰਵਿਤ (SAMVIT) ਹਾਂ, ਤੁਹਾਡਾ ਬਹੁ-ਭਾਸ਼ਾਈ ਸਰਕਾਰੀ ਭਲਾਈ AI ਸਲਾਹਕਾਰ।**\n\nਅੱਜ ਮੈਂ ਤੁਹਾਡੀ ਕੀ ਮਦਦ ਕਰ ਸਕਦਾ ਹਾਂ? ਤੁਸੀਂ ਕਿਸਾਨਾਂ, ਸਿਹਤ, ਰਿਹਾਇਸ਼, ਵਜ਼ੀਫ਼ੇ, ਪੈਨਸ਼ਨ ਜਾਂ ਦਿਵਿਆਂਗਜਨ ਭਲਾਈ ਸਕੀਮਾਂ ਬਾਰੇ ਪੁੱਛ ਸਕਦੇ ਹੋ।",
            'en': "👋 **Hello! I am SAMVIT, your multilingual citizen welfare AI advisor.**\n\nHow can I assist you today? You can ask about government welfare schemes for farmers, healthcare, housing, student scholarships, pensions, or disability (Divyangjan) support."
        }
        text = greetings.get(lang, greetings['en'])
        return {
            'reply': text,
            'response': text,
            'schemes': [],
            'options': LOCALIZED_QUICK_ACTIONS.get(lang, LOCALIZED_QUICK_ACTIONS['en']),
            'buttons': [],
            'lang': lang
        }

    elif intent == 'help':
        if lang == 'hi':
            text = (
                "**संवित (SAMVIT) नागरिक कल्याण AI की प्रमुख सुविधाएं:**\n\n"
                "1. 🔎 **योजना खोज:** अपनी आवश्यकता अनुसार 50+ केंद्र व राज्य सरकार की सत्यापित कल्याणकारी योजनाएं खोजें।\n"
                "2. 📋 **पारदर्शी पात्रता मूल्यांकन:** आयु, आय और वर्ग के आधार पर स्पष्ट पास/फेल पात्रता जांच।\n"
                "3. 📄 **दस्तावेज़ चेकर & OCR:** आवेदन करने से पूर्व आधार, पैन और प्रमाण पत्रों की स्वतः जांच व विसंगति पहचान।\n\n"
                "आप किस सेवा का उपयोग करना चाहते हैं?"
            )
        elif lang == 'mr':
            text = (
                "**संवित (SAMVIT) नागरिक कल्याण AI ची प्रमुख वैशिष्ट्ये:**\n\n"
                "1. 🔎 **योजना शोध:** तुमच्या गरजेनुसार 50+ केंद्र व राज्य शासकीय कल्याणकारी योजना शोधा.\n"
                "2. 📋 **पारदर्शक पात्रता तपासणी:** वय, उत्पन्न आणि प्रवर्गावरून बिनचूक पात्रता मूल्यांकन.\n"
                "3. 📄 **कागदपत्र तपासक & OCR:** अर्ज करण्यापूर्वी आधार, पॅन आणि प्रमाणपत्रांची स्वयंचलित पडताळणी.\n\n"
                "तुम्हाला कोणती सेवा वापरायची आहे?"
            )
        elif lang == 'gu':
            text = (
                "**સંવિત (SAMVIT) નાગરિક કલ્યાણ AI ની મુખ્ય સેવાઓ:**\n\n"
                "1. 🔎 **યોજના શોધ:** 50+ કેન્દ્રીય અને રાજ્ય સરકારની ચકાસાયેલી કલ્યાણકારી યોજનાઓ શોધો.\n"
                "2. 📋 **પારદર્શક પાત્રતા મૂલ્યાંકન:** ઉંમર, આવક અને શ્રેણીના આધારે સ્પષ્ટ પાત્રતા તપાસ.\n"
                "3. 📄 **દસ્તાવેજ તપાસનાર & OCR:** અરજી કરતા પહેલા આધાર, પાન અને પ્રમાણપત્રોની આપોઆપ ચકાસણી.\n\n"
                "આપ કઈ સેવાનો ઉપયોગ કરવા માંગો છો?"
            )
        else:
            text = (
                "**SAMVIT Citizen Welfare AI Capabilities:**\n\n"
                "1. 🔎 **Welfare Scheme Discovery:** Intelligent matching across 50+ verified Central & State citizen welfare programs.\n"
                "2. 📋 **Explainable Smart Eligibility:** Deterministic pass/fail evaluation based on age, income ceiling, and category without guesswork.\n"
                "3. 📄 **Document Checker & OCR:** Automated document checklist verification, text extraction, and cross-document discrepancy detection before you apply.\n\n"
                "How would you like to proceed?"
            )
        btn_dict = LOCALIZED_BUTTON_LABELS.get(lang) or LOCALIZED_BUTTON_LABELS['en']
        return {
            'reply': text,
            'response': text,
            'schemes': [],
            'buttons': [
                {"label": f"{btn_dict['eligibility']} →", "url": url_for('schemes.smart_match')},
                {"label": f"{btn_dict['checker']} →", "url": url_for('documents.checker')}
            ],
            'options': [],
            'lang': lang
        }

    elif intent == 'offtopic':
        if lang == 'hi':
            text = (
                "मैं संवित (SAMVIT) हूँ — केवल भारत सरकार की कल्याणकारी योजनाओं, पात्रता जांच और दस्तावेज़ सत्यापन के लिए समर्पित AI मार्गदर्शक।\n\n"
                "मैं सामान्य ज्ञान या अन्य बाहरी विषयों पर उत्तर देने में असमर्थ हूँ। कृपया किसान सब्सिडी, स्वास्थ्य बीमा (आयुष्मान), छात्रवृत्ति, पेंशन, आवास या दिव्यांगजन योजनाओं के बारे में पूछें।"
            )
        elif lang == 'mr':
            text = (
                "मी संवित (SAMVIT) आहे — केवळ शासकीय कल्याणकारी योजना, पात्रता मूल्यांकन आणि कागदपत्र पडताळणीसाठी समर्पित AI सहाय्यक.\n\n"
                "मी इतर सामान्य विषयांवर उत्तर देऊ शकत नाही. कृपया शेतकरी योजना, आरोग्य विमा, शिष्यवृत्ती, पेन्शन, घरकुल किंवा दिव्यांगजन योजनांबद्दल विचारा."
            )
        elif lang == 'gu':
            text = (
                "હું સંવિત (SAMVIT) છું — માત્ર ભારત સરકારની કલ્યાણકારી યોજનાઓ, પાત્રતા તપાસ અને દસ્તાવેજ ચકાસણી માટે સમર્પિત AI માર્ગદર્શક.\n\n"
                "કૃપા કરીને ખેડૂત સબસિડી, આયુષ્માન ભારત આરોગ્ય, શિષ્યવૃત્તિ, આવાસ કે દિવ્યાંગજન યોજનાઓ વિશે પૂછો."
            )
        else:
            text = (
                "I am SAMVIT, an AI guide dedicated specifically to Indian government citizen welfare schemes, eligibility verification, and document auditing.\n\n"
                "I cannot answer general trivia or off-topic requests. However, I would be delighted to assist you with farmer subsidies, Ayushman Bharat healthcare, scholarships, housing grants, or pensions. What welfare support do you need?"
            )
        btn_dict = LOCALIZED_BUTTON_LABELS.get(lang) or LOCALIZED_BUTTON_LABELS['en']
        return {
            'reply': text,
            'response': text,
            'schemes': [],
            'buttons': [
                {"label": btn_dict['explore'], "url": url_for('schemes.list_schemes')}
            ],
            'options': LOCALIZED_QUICK_ACTIONS.get(lang, LOCALIZED_QUICK_ACTIONS['en'])[:4],
            'lang': lang
        }

    return None

    return None


@chatbot_bp.route('/chatbot/query', methods=['POST'])
def chatbot_query():
    data = request.get_json(force=True, silent=True) or {}
    msg = (data.get('message') or data.get('action') or '').strip()
    action = data.get('action')

    # Prioritize explicitly requested language code from UI selector
    req_lang = (data.get('language') or data.get('lang') or '').strip().lower()
    if req_lang in SUPPORTED_LANGS:
        lang = req_lang
    else:
        detected_lang, _ = guess_language_detailed(msg)
        lang = detected_lang if detected_lang in SUPPORTED_LANGS else 'en'

    # Handle quick action pills
    btn_dict = LOCALIZED_BUTTON_LABELS.get(lang) or LOCALIZED_BUTTON_LABELS['en']
    if action == 'find_scheme':
        return jsonify({
            'reply': _t(lang, "greeting") + "\n\nTell me about your occupation or household need (e.g. *farmer, student, senior citizen, housing*).",
            'options': LOCALIZED_QUICK_ACTIONS.get(lang, LOCALIZED_QUICK_ACTIONS['en']),
            'lang': lang
        })
    elif action == 'check_eligibility':
        return jsonify({
            'reply': "You can evaluate your exact welfare eligibility transparently using our **Smart Eligibility Checker** with pass/fail criteria.",
            'buttons': [
                {"label": f"{btn_dict['eligibility']} →", "url": url_for('schemes.smart_match')}
            ],
            'lang': lang
        })
    elif action == 'required_docs':
        return jsonify({
            'reply': "Most Central & State welfare benefits require:\n• **Identity:** Aadhaar Card / Voter ID\n• **Income:** Income Certificate from Tehsildar\n• **Disbursement:** Bank Passbook linked with Aadhaar (DBT-enabled)\n• **Category:** Caste / Domicile Certificate (if applicable)\n\nYou can upload and verify all documents in our **Document Checker** with automated OCR and inconsistency detection.",
            'buttons': [
                {"label": f"{btn_dict['checker']} →", "url": url_for('documents.checker')}
            ],
            'lang': lang
        })
    elif action in ('farmers', 'PM-KISAN', 'PM-KISAN Scheme'):
        msg = "PM-KISAN and farmer schemes"
    elif action in ('health', 'Ayushman Bharat'):
        msg = "Ayushman Bharat PM-JAY health insurance"
    elif action in ('pension', 'Atal Pension Yojana'):
        msg = "Atal Pension Yojana retirement pension"
    elif action in ('scholarships',):
        msg = "Student scholarships NSP Pragati"
    elif action in ('disability', 'Disability Schemes'):
        msg = "Disability and Divyangjan welfare schemes ADIP IGNDPS"

    # Normalize common category keywords from quick chips across languages
    low_msg = (msg or action or '').lower()
    if any(k in low_msg for k in ['farmer', 'kisan', 'khedut', 'chasi', 'raita', 'vivasayi', 'rythu', 'कृषि', 'शेतकरी', 'ખેતી', 'ਕਿਸਾਨ']):
        msg = "farmer agriculture subsidy schemes"
    elif any(k in low_msg for k in ['health', 'ayushman', 'swasthya', 'aarogya', 'hospital', 'आरोग्य', 'ਸਿਹਤ', 'சுகாதாரம்', 'ఆరోగ్య']):
        msg = "health insurance Ayushman Bharat hospitalization"
    elif any(k in low_msg for k in ['scholarship', 'education', 'shishya', 'chhatravritti', 'shiksha', 'ವಿದ್ಯಾರ್ಥಿ', 'ವಿದ್ಯಾ', 'கல்வி']):
        msg = "student scholarship education assistance"
    elif any(k in low_msg for k in ['divyang', 'disability', 'handicapped', 'apang', 'udid', 'వికలాంగుల', 'மாற்றுத்திறனாளி']):
        msg = "disability divyangjan welfare assistive aid"
    elif any(k in low_msg for k in ['check eligibility', 'पात्रता', 'પાત્રતા', 'যোগ্যতা', 'తనిఖీ', 'பரிசீಲ']):
        action = 'check_eligibility'
    elif any(k in low_msg for k in ['document checker', 'दस्तावेज़', 'कागदपत्र', 'દસ્તાવેજ', 'নথি', 'ದಾಖಲೆ']):
        action = 'required_docs'

    # Intent routing BEFORE scheme retrieval
    intent = detect_conversational_intent(msg)
    if intent in ('greeting', 'help', 'offtopic'):
        return jsonify(get_conversational_reply(intent, lang))

    # Retrieve matching scheme cards from RAG knowledge base first
    rag_matches = retrieve(msg, lang=lang, top_k=3)
    if not rag_matches:
        rag_matches = fallback_match_schemes(msg)

    # Conversational Answer using SAMVIT AI Engine passed with actual retrieved schemes
    ai_reply = ask_ai(msg, target_lang=lang, matched_schemes=rag_matches)

    cards = [_scheme_card(s, lang) for s in rag_matches] if rag_matches else []

    # 100% Target Language Action Buttons
    btn_dict = LOCALIZED_BUTTON_LABELS.get(lang) or LOCALIZED_BUTTON_LABELS['en']
    buttons = []
    if cards:
        first_name = cards[0].get('name') or ''
        first_url = cards[0].get('official_url') or cards[0].get('official_source')
        if first_url and not first_url.endswith('india.gov.in/'):
            apply_label = btn_dict.get('apply', 'Apply on Official Portal')
            buttons.append({
                "label": f"{apply_label} ({first_name})" if first_name else apply_label,
                "url": first_url
            })
        buttons.append({
            "label": f"{btn_dict['eligibility']} ({first_name})" if first_name else btn_dict['eligibility'],
            "url": url_for('schemes.smart_match')
        })
        buttons.append({
            "label": btn_dict['explore'],
            "url": url_for('schemes.list_schemes')
        })
    else:
        # Clarification / fallback response: only display "View All Schemes" in active response language
        buttons.append({
            "label": btn_dict['explore'],
            "url": url_for('schemes.list_schemes')
        })

    return jsonify({
        'reply': ai_reply,
        'response': ai_reply,
        'schemes': cards,
        'buttons': buttons,
        'lang': lang
    })


# --------------------------------------------------------------------------
# SAARTHI Chatbot Compatible Endpoints (/api/chat, /api/schemes, /api/eligibility/*)
# --------------------------------------------------------------------------

@chatbot_bp.route("/api/schemes")
def api_schemes():
    lang = request.args.get("lang", "en")
    category = request.args.get("category")
    schemes = get_by_category(category) if category else load_schemes()
    return jsonify([_scheme_card(s, lang) for s in schemes])


@chatbot_bp.route("/api/schemes/<scheme_id>")
def api_scheme_detail(scheme_id):
    lang = request.args.get("lang", "en")
    scheme = get_by_id(scheme_id)
    if not scheme:
        return jsonify({"error": "not_found"}), 404
    return jsonify(_scheme_detail(scheme, lang))


@chatbot_bp.route("/api/chat", methods=["POST"])
def api_chat():
    try:
        data = request.get_json(force=True, silent=True) or {}
    except Exception:
        return jsonify({"error": "invalid_json", "text": "Please provide a valid query."}), 400

    message = (data.get("message") or "").strip()
    session_id = data.get("session_id") or str(uuid.uuid4())
    lang_pref = data.get("lang") or "auto"

    detected_lang, _ = guess_language_detailed(message)
    lang = lang_pref if lang_pref in SUPPORTED_LANGS else (detected_lang if detected_lang in SUPPORTED_LANGS else "en")

    if not message:
        return jsonify({
            "session_id": session_id,
            "lang": lang,
            "reply_type": "text",
            "text": _t(lang, "greeting"),
            "schemes": []
        })

    conv = CONVERSATIONS.setdefault(session_id, {"history": [], "lang": lang})
    conv["history"].append({"role": "user", "text": message})

    # Conversational intent check BEFORE scheme retrieval
    intent = detect_conversational_intent(message)
    if intent in ('greeting', 'help', 'offtopic'):
        c_reply = get_conversational_reply(intent, lang)
        reply = {
            "session_id": session_id,
            "lang": lang,
            "reply_type": "text",
            "text": c_reply['reply'],
            "schemes": []
        }
        conv["history"].append({"role": "bot", "text": reply["text"]})
        return jsonify(reply)

    # Retrieve matching schemes
    matches = retrieve(message, lang=lang, top_k=3)
    if matches:
        first = matches[0]
        text = _t(lang, "found_scheme_confirm", name=first["name"].get(lang) or first["name"].get("en"), summary=(first["summary"].get(lang) or first["summary"].get("en"))[:120])
        reply = {
            "session_id": session_id,
            "lang": lang,
            "reply_type": "scheme_match",
            "text": text,
            "schemes": [_scheme_card(s, lang) for s in matches[:2]]
        }
    else:
        ai_resp = ask_ai(message, target_lang=lang)
        reply = {
            "session_id": session_id,
            "lang": lang,
            "reply_type": "text",
            "text": ai_resp,
            "schemes": []
        }

    conv["history"].append({"role": "bot", "text": reply["text"]})
    return jsonify(reply)


@chatbot_bp.route("/api/eligibility/start", methods=["POST"])
def api_eligibility_start():
    data = request.get_json(force=True, silent=True) or {}
    scheme_id = data.get("scheme_id")
    session_id = data.get("session_id") or str(uuid.uuid4())
    lang = data.get("lang", "en")

    flows_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "knowledge_base", "eligibility_flows.json")
    if not os.path.exists(flows_path):
        flows_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "knowledge_base", "eligibility_flows.json")

    flows = {}
    if os.path.exists(flows_path):
        with open(flows_path, encoding='utf-8') as f:
            flows = json.load(f)

    questions = flows.get(scheme_id) or []
    if not questions:
        scheme = get_by_id(scheme_id)
        name = (scheme and scheme["name"].get(lang)) or scheme_id or "Scheme"
        return jsonify({
            "session_id": session_id,
            "scheme_id": scheme_id,
            "done": True,
            "eligible": True,
            "message": _t(lang, "eligibility_done_pass", name=name)
        })

    ELIGIBILITY_SESSIONS[session_id] = {
        "scheme_id": scheme_id,
        "questions": questions,
        "idx": 0,
        "lang": lang
    }

    q0 = questions[0]["q"].get(lang) or questions[0]["q"].get("en")
    scheme = get_by_id(scheme_id)
    name = (scheme and scheme["name"].get(lang)) or scheme_id
    intro = _t(lang, "eligibility_intro", name=name)

    return jsonify({
        "session_id": session_id,
        "scheme_id": scheme_id,
        "done": False,
        "question": f"{intro}\n\n{q0}",
        "idx": 0
    })


@chatbot_bp.route("/api/eligibility/answer", methods=["POST"])
def api_eligibility_answer():
    data = request.get_json(force=True, silent=True) or {}
    session_id = data.get("session_id")
    answer_text = (data.get("answer") or "").strip()

    sess = ELIGIBILITY_SESSIONS.get(session_id)
    if not sess:
        return jsonify({"error": "session_expired", "message": "Eligibility session expired. Please start again."}), 400

    lang = sess.get("lang", "en")
    idx = sess["idx"]
    questions = sess["questions"]
    scheme_id = sess["scheme_id"]
    current_q = questions[idx]

    yes = _is_yes(answer_text)
    no = _is_no(answer_text)
    if not yes and not no:
        return jsonify({
            "session_id": session_id,
            "done": False,
            "question": _t(lang, "ask_yes_no") + f"\n\n{current_q['q'].get(lang) or current_q['q'].get('en')}",
            "idx": idx
        })

    user_yes = yes
    req_yes = current_q.get("yes", True)
    if user_yes != req_yes:
        # Ineligible
        scheme = get_by_id(scheme_id)
        name = (scheme and scheme["name"].get(lang)) or scheme_id
        reason = current_q.get("no_reason") or "Criteria not fulfilled"
        ELIGIBILITY_SESSIONS.pop(session_id, None)
        return jsonify({
            "session_id": session_id,
            "done": True,
            "eligible": False,
            "message": _t(lang, "eligibility_done_fail", name=name) + f"\n\n*Reason:* {reason}"
        })

    # Passed this question
    sess["idx"] += 1
    if sess["idx"] >= len(questions):
        scheme = get_by_id(scheme_id)
        name = (scheme and scheme["name"].get(lang)) or scheme_id
        ELIGIBILITY_SESSIONS.pop(session_id, None)
        return jsonify({
            "session_id": session_id,
            "done": True,
            "eligible": True,
            "message": _t(lang, "eligibility_done_pass", name=name)
        })

    next_q = questions[sess["idx"]]["q"].get(lang) or questions[sess["idx"]]["q"].get("en")
    return jsonify({
        "session_id": session_id,
        "done": False,
        "question": next_q,
        "idx": sess["idx"]
    })


@chatbot_bp.route("/api/stt", methods=["POST"])
def api_stt():
    """
    Fallback server-side speech-to-text endpoint.
    """
    return jsonify({
        "success": False,
        "text": "",
        "message": "Please use browser-native Web Speech API microphone button."
    })

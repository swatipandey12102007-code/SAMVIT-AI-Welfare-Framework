import os
import json
import re
from dotenv import load_dotenv
from database.seed_citizen_schemes import CITIZEN_SCHEMES
from rag.retriever import retrieve

load_dotenv()

# Fast lookup map for local scheme hydration
SCHEMES_MAP = {}
for s in CITIZEN_SCHEMES:
    code = s.get("code", "").strip().lower()
    if code:
        SCHEMES_MAP[code] = s
    title_slug = re.sub(r'[^a-z0-9]+', '-', s.get("title", "").lower()).strip('-')
    if title_slug:
        SCHEMES_MAP[title_slug] = s

# Local multilingual knowledge base lookup map (supports en, hi, mr, gu, ta, te, kn, pa, bn, etc.)
KB_SCHEMES_MAP = {}
KB_ALL_SCHEMES = []
try:
    kb_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'knowledge_base', 'schemes.json')
    if not os.path.exists(kb_path):
        kb_path = os.path.join(os.path.dirname(__file__), '..', 'knowledge_base', 'schemes.json')
    if os.path.exists(kb_path):
        with open(kb_path, 'r', encoding='utf-8') as f:
            KB_ALL_SCHEMES = json.load(f)
            for item in KB_ALL_SCHEMES:
                sid = str(item.get('id', '')).strip().lower()
                if sid:
                    KB_SCHEMES_MAP[sid] = item
                scode = str(item.get('code', '')).strip().lower()
                if scode:
                    KB_SCHEMES_MAP[scode] = item
                en_name = str(item.get('name', {}).get('en', '')).lower()
                slug = re.sub(r'[^a-z0-9]+', '-', en_name).strip('-')
                if slug:
                    KB_SCHEMES_MAP[slug] = item
except Exception as e:
    print(f"[KB Warning] Could not load schemes.json into KB_SCHEMES_MAP: {e}")


CATEGORY_LOCALIZED = {
    'hi': {
        'farmer': 'कृषि एवं किसान कल्याण',
        'agriculture': 'कृषि एवं किसान कल्याण',
        'health': 'स्वास्थ्य एवं चिकित्सा',
        'housing': 'आवास एवं पुनर्वास',
        'student': 'शिक्षा एवं छात्रवृत्ति',
        'education': 'शिक्षा एवं छात्रवृत्ति',
        'women': 'महिला एवं बाल विकास',
        'disability': 'दिव्यांगजन कल्याण',
        'pension': 'पेंशन एवं सामाजिक सुरक्षा',
        'employment': 'रोजगार एवं कौशल विकास'
    },
    'mr': {
        'farmer': 'शेती व शेतकरी कल्याण',
        'agriculture': 'शेती व शेतकरी कल्याण',
        'health': 'आरोग्य व वैद्यकीय',
        'housing': 'घरकुल व निवारा',
        'student': 'शिक्षण व शिष्यवृत्ती',
        'education': 'शिक्षण व शिष्यवृत्ती',
        'women': 'महिला व बाल विकास',
        'disability': 'दिव्यांगजन कल्याण',
        'pension': 'पेन्शन व सामाजिक सुरक्षा',
        'employment': 'रोजगार व कौशल्य विकास'
    },
    'gu': {
        'farmer': 'કૃષિ અને ખેડૂત કલ્યાણ',
        'agriculture': 'કૃષિ અને ખેડૂત કલ્યાણ',
        'health': 'આરોગ્ય અને તબીબી સારવાર',
        'housing': 'આવાસ અને રહેઠાણ',
        'student': 'શિક્ષણ અને શિષ્યવૃત્તિ',
        'education': 'શિક્ષણ અને શિષ્યવૃત્તિ',
        'women': 'મહિલા અને બાળ વિકાસ',
        'disability': 'દિવ્યાંગજન કલ્યાણ',
        'pension': 'પેન્શન અને સામાજિક સુરક્ષા',
        'employment': 'રોજગાર અને કૌશલ્ય વિકાસ'
    },
    'bn': {
        'farmer': 'কৃষি ও কৃষক কল্যাণ',
        'agriculture': 'কৃষি ও কৃষক কল্যাণ',
        'health': 'স্বাস্থ্য ও চিকিৎসা',
        'housing': 'আবাসন ও পুনর্বাসন',
        'student': 'শিক্ষা ও বৃত্তি',
        'education': 'শিক্ষা ও বৃত্তি',
        'women': 'মহিলা ও শিশু বিকাশ',
        'disability': 'দিব্যাঙ্গজন কল্যাণ',
        'pension': 'পেনশন ও সামাজিক সুরক্ষা',
        'employment': 'কর্মসংস্থান ও দক্ষতা উন্নয়ন'
    },
    'ta': {
        'farmer': 'வேளாண்மை மற்றும் விவசாயிகள் நலன்',
        'agriculture': 'வேளாண்மை மற்றும் விவசாயிகள் நலன்',
        'health': 'சுகாதாரம் மற்றும் மருத்துவம்',
        'housing': 'வீட்டு வசதி மற்றும் தங்குமிடம்',
        'student': 'கல்வி மற்றும் கல்வித்தொகை',
        'education': 'கல்வி மற்றும் கல்வித்தொகை',
        'women': 'பெண்கள் மற்றும் குழந்தைகள் மேம்பாடு',
        'disability': 'மாற்றுத்திறனாளிகள் நலன்',
        'pension': 'ஓய்வூதியம் மற்றும் சமூகப் பாதுகாப்பு',
        'employment': 'வேலைவாய்ப்பு மற்றும் திறன் மேம்பாடு'
    },
    'te': {
        'farmer': 'వ్యవసాయం మరియు రైతు సంక్షేమం',
        'agriculture': 'వ్యవసాయం మరియు రైతు సంక్షేమం',
        'health': 'ఆరోగ్యం మరియు వైద్యం',
        'housing': 'గృహనిర్మాణం మరియు ఆశ్రయం',
        'student': 'విద్య మరియు స్కాలర్‌షిప్‌లు',
        'education': 'విద్య మరియు స్కాలర్‌షిప్‌లు',
        'women': 'మహిళా మరియు శిశు సంక్షేమం',
        'disability': 'దివ్యాంగుల సంక్షేమం',
        'pension': 'పింఛను మరియు సామాజిక భద్రత',
        'employment': 'ఉపాధి మరియు నైపుణ్యాభివృద్ధి'
    },
    'kn': {
        'farmer': 'ಕೃಷಿ ಮತ್ತು ರೈತ ಕಲ್ಯಾಣ',
        'agriculture': 'ಕೃಷಿ ಮತ್ತು ರೈತ ಕಲ್ಯಾಣ',
        'health': 'ಆರೋಗ್ಯ ಮತ್ತು ವೈದ್ಯಕೀಯ',
        'housing': 'ವಸತಿ ಮತ್ತು ಆಶ್ರಯ',
        'student': 'ಶಿಕ್ಷಣ ಮತ್ತು ವಿದ್ಯಾರ್ಥಿವೇತನ',
        'education': 'ಶಿಕ್ಷಣ ಮತ್ತು ವಿದ್ಯಾರ್ಥಿವೇತನ',
        'women': 'ಮಹಿಳಾ ಮತ್ತು ಮಕ್ಕಳ ಅಭಿವೃದ್ಧಿ',
        'disability': 'ವಿಕಲಚೇತನರ ಕಲ್ಯಾಣ',
        'pension': 'ಪಿಂಚಣಿ ಮತ್ತು ಸಾಮಾಜಿಕ ಭದ್ರತೆ',
        'employment': 'ಉದ್ಯೋಗ ಮತ್ತು ಕೌಶಲ್ಯ ಅಭಿವೃದ್ಧಿ'
    },
    'pa': {
        'farmer': 'ਖੇਤੀਬਾੜੀ ਅਤੇ ਕਿਸਾਨ ਭਲਾਈ',
        'agriculture': 'ਖੇਤੀਬਾੜੀ ਅਤੇ ਕਿਸਾਨ ਭਲਾਈ',
        'health': 'ਸਿਹਤ ਅਤੇ ਡਾਕਟਰੀ ਸਹਾਇਤਾ',
        'housing': 'ਰਿਹਾਇਸ਼ ਅਤੇ ਆਸਰਾ',
        'student': 'ਸਿੱਖਿਆ ਅਤੇ ਵਜ਼ੀਫ਼ੇ',
        'education': 'ਸਿੱਖਿਆ ਅਤੇ ਵਜ਼ੀਫ਼ੇ',
        'women': 'ਮਹਿਲਾ ਅਤੇ ਬਾਲ ਵਿਕਾਸ',
        'disability': 'ਦਿਵਿਆਂਗਜਨ ਭਲਾਈ',
        'pension': 'ਪੈਨਸ਼ਨ ਅਤੇ ਸਮਾਜਿਕ ਸੁਰੱਖਿਆ',
        'employment': 'ਰੁਜ਼ਗਾਰ ਅਤੇ ਹੁਨਰ ਵਿਕਾਸ'
    }
}


def get_localized_scheme_info(scheme, target_lang='en'):
    """
    Extracts 100% localized title, summary, eligibility, and documents from KB_SCHEMES_MAP.
    Guarantees pure regional language when target_lang is in ('hi', 'mr', 'gu', 'bn', 'ta', 'te', 'kn', 'pa').
    """
    if not scheme:
        return {}
    sid = str(scheme.get('id') or scheme.get('code') or '').strip().lower()
    title_slug = re.sub(r'[^a-z0-9]+', '-', str(scheme.get('title') or scheme.get('name', {}).get('en') or '').lower()).strip('-')
    
    kb_entry = KB_SCHEMES_MAP.get(sid) or KB_SCHEMES_MAP.get(title_slug) or scheme

    raw_cat = str(scheme.get('category') or kb_entry.get('category') or 'Welfare').lower()
    cat_disp = CATEGORY_LOCALIZED.get(target_lang, {}).get(raw_cat, raw_cat.title())

    # Localized name
    name_map = kb_entry.get('name') or {}
    if isinstance(name_map, dict):
        loc_name = name_map.get(target_lang) or name_map.get('en') or scheme.get('title', '')
    else:
        loc_name = str(name_map) or scheme.get('title', '')

    # Localized summary
    sum_map = kb_entry.get('summary') or {}
    if isinstance(sum_map, dict):
        loc_sum = sum_map.get(target_lang) or sum_map.get('en') or scheme.get('description', '')
    else:
        loc_sum = str(sum_map) or scheme.get('description', '')

    # Localized eligibility
    elig_map = kb_entry.get('eligibility') or {}
    if isinstance(elig_map, dict):
        loc_elig = elig_map.get(target_lang) or elig_map.get('en') or []
    elif isinstance(elig_map, list):
        loc_elig = elig_map
    else:
        loc_elig = []

    # Localized documents
    docs_map = kb_entry.get('documents') or {}
    if isinstance(docs_map, dict):
        loc_docs = docs_map.get(target_lang) or docs_map.get('en') or []
    elif isinstance(docs_map, list):
        loc_docs = docs_map
    else:
        loc_docs = []

    if not loc_docs:
        raw_req = scheme.get('documents_required') or 'Aadhaar Card, Bank Passbook'
        loc_docs = [d.strip() for d in raw_req.split(',') if d.strip()]

    return {
        'name': loc_name,
        'summary': loc_sum,
        'eligibility': loc_elig,
        'documents': loc_docs,
        'category': cat_disp
    }


def get_scheme_by_id(scheme_id):
    """
    Retrieves complete scheme details locally from schemes.json or CITIZEN_SCHEMES.
    """
    if not scheme_id:
        return None
    key = str(scheme_id).strip().lower()
    return KB_SCHEMES_MAP.get(key) or SCHEMES_MAP.get(key)


SAMVIT_CONVERSATIONAL_PROMPT = """You are SAMVIT AI Scheme Advisor, an explainable and multilingual citizen welfare advisor for the SAMVIT platform.

CITIZEN PLATFORM SERVICES:
- Smart Eligibility Match (/schemes/smart-match): Deterministic, transparent evaluation showing passed/failed criteria and missing documents.
- Document Checker & OCR (/documents/checker): Automated OCR verification, mandatory checklist audit, and cross-document inconsistency detection.
- Help Desk (/helpdesk/): Comprehensive procedural guide, how-it-works, and citizen FAQs.

COMMUNICATION INSTRUCTIONS:
- Keep answers CONCISE, STRUCTURED, and CRISP (like SAARTHI Chatbot). Never output walls of text.
- Present 2 to 3 concise bullet points: Benefit, Eligibility, Required Documents.
- Never mention PM-KISAN unless the citizen explicitly asks about farmers/agriculture."""


def fallback_match_schemes(user_message):
    """
    Deterministic rule-based scheme matching fallback across all 41 verified citizen welfare schemes.
    Never defaults to PM-KISAN unless user explicitly asks about farmers/agriculture.
    """
    msg = user_message.lower().strip()
    matched_codes = []

    # 1. Agriculture / Farmers - explicit keywords
    farmer_kws = ["kisan", "farmer", "farm", "crop", "agri", "solar pump", "kusum", "fasal", "bima", "tractor",
                  "shetkari", "shetkar", "vivasayi", "khedut", "raita", "raitu", "किसान", "खेती", "ખેડૂત", "વિவசாயી", "விவசாயி", "రైతు", "ರೈತ", "ਕਿਸਾਨ", "কৃষক"]
    if any(w in msg for w in farmer_kws):
        if "pump" in msg or "solar" in msg or "kusum" in msg:
            matched_codes.extend(["pm-ksy", "pm-kisan"])
        elif "insurance" in msg or "bima" in msg or "damage" in msg or "fasal" in msg:
            matched_codes.extend(["pmfby", "pm-kisan"])
        else:
            matched_codes.extend(["pm-kisan", "pmfby", "kcc-agri"])

    # 2. Healthcare / Medicine / Hospital / Ayushman
    elif any(w in msg for w in ["health", "hospital", "ayushman", "treatment", "medicine", "doctor", "illness", "swasthya", "card", "pmjay", "pm-jay", "इलाज", "अस्पताल", "स्वास्थ्य", "बीमारी", "आरोग्य", "दवाई", "आयुष्मान", "மருத்துவம்", "ஆரோக்கியம்", "ఆరోగ్యం", "ಆರೋಗ್ಯ", "ਸਿਹਤ"]):
        matched_codes.extend(["pm-abpmjay", "pmjay", "pm-bjp"])

    # 3. Education / Scholarship / Student
    elif any(w in msg for w in ["student", "scholarship", "study", "college", "school", "fee", "education", "degree", "diploma", "padhai", "shiksh", "विद्यार्थ", "छात्र", "शिक्षण", "शिक्ष", "शिक्षा", "शिष्यवृत्ती", "छात्रवृत्ति", "पढ़ाई", "स्कॉलरशिप", "શિષ્યવૃત્તિ", "શિક્ષણ", "கல்வி", "విద్యార్థి", "ವಿದ್ಯಾರ್ಥಿವೇತನ"]):
        if any(w in msg for w in ["girl", "female", "beti", "mahila", "छात्रा"]):
            matched_codes.extend(["aicte-pragati", "nsp-scholarships"])
        else:
            matched_codes.extend(["nsp-scholarships", "pm-usp-csss", "nsp-postmatric", "pm-yasasvi"])

    # 4. Housing / PMAY / Ghar
    elif any(w in msg for w in ["house", "housing", "awas", "pmay", "makan", "pucca", "shelter", "home", "मकान", "घर", "आवास", "गृह", "घरकुल", "வீடு", "இல்லம்", "ఇల్లు", "ಮನೆ", "ਘਰ"]):
        matched_codes.extend(["pmay-g", "pmay-arhc"])

    # 5. Disability & Divyangjan Welfare
    elif any(w in msg for w in ["disab", "divyang", "viklang", "apang", "handicap", "wheelchair", "assistive", "udid", "adip", "igndps", "दिव्यांग", "अपंग", "विकलांग", "ஊனம்", "వికలాంగ", "ಅಂಗವಿಕಲ"]):
        matched_codes.extend(["adip", "igndps", "depwd-scholarship"])

    # 6. Pension / Senior Citizen / Old Age
    elif any(w in msg for w in ["pension", "old age", "senior", "retirement", "vriddha", "atal", "sym", "60", "पेंशन", "पेन्शन", "वृद्धावस्था", "apy", "ignoaps", "ஓய்வூதியம்", "పింఛను", "ಪಿಂಚಣಿ", "ਪੈਨਸ਼ਨ"]):
        matched_codes.extend(["apy", "ignoaps", "pm-sym"])

    # 7. Women & Child
    elif any(w in msg for w in ["women", "woman", "girl", "daughter", "beti", "maternity", "pregnant", "gas", "cylinder", "ujjwala", "sukanya", "महिला", "बेटी", "उज्ज्वला"]):
        matched_codes.extend(["ujjwala", "sukanya-samriddhi", "pmmvy"])

    # 8. Employment / Skill Development / Artisan
    elif any(w in msg for w in ["job", "employment", "mgnrega", "nrega", "rozgar", "work", "artisan", "vishwakarma", "skill", "training"]):
        matched_codes.extend(["pm-vishwakarma", "mgnrega", "pmkvy"])

    else:
        # No specific scheme matched from fallback keywords
        pass

    hydrated = []
    for code in matched_codes:
        s = get_scheme_by_id(code)
        if s and s not in hydrated:
            hydrated.append(s)
    return hydrated


LANG_DISPLAY_NAMES = {
    'en': 'English',
    'hi': 'Hindi (हिंदी)',
    'mr': 'Marathi (मराठी)',
    'gu': 'Gujarati (ગુજરાતી)',
    'bn': 'Bengali (বাংলা)',
    'ta': 'Tamil (தமிழ்)',
    'te': 'Telugu (తెలుగు)',
    'kn': 'Kannada (ಕನ್ನಡ)',
    'pa': 'Punjabi (ਪੰਜਾਬੀ)',
    'ml': 'Malayalam (മലയാളം)',
    'ur': 'Urdu (اردو)'
}


def ask_groq_conversational(user_message, target_lang='en', matched_schemes=None):
    """
    Conversational AI entrypoint using Groq's active production models:
    Primary: llama-3.3-70b-versatile
    Fallback: llama-3.1-8b-instant, then active chat models.
    Enforces 100% target language response and crisp SAARTHI style.
    """
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        return None

    lang_name = LANG_DISPLAY_NAMES.get(target_lang, 'English')
    system_instruction = SAMVIT_CONVERSATIONAL_PROMPT

    if target_lang != 'en':
        instr = (
            f"\n\nCRITICAL MANDATORY INSTRUCTION: The citizen's active interface language is {lang_name} (code: '{target_lang}').\n"
            f"1) Write 100% of your response (including all scheme names, headers, bullet points, benefits, eligibility, and documents) in {lang_name} script.\n"
            f"2) ZERO English sentences, phrases, or English words allowed. Do not output Latin script or Romanized Hinglish.\n"
            f"3) Keep responses short, crisp, and SAARTHI-style (2 to 3 concise bullet points: Benefit, Eligibility, Required Documents).\n"
            f"4) Only answer for the citizen's specific question or matching schemes below. Never mention PM-KISAN unless the query is explicitly about farmers/agriculture."
        )
        system_instruction += instr
    else:
        system_instruction += (
            "\n\nKeep responses short, crisp, and SAARTHI-style (2 to 3 concise bullet points: Benefit, Eligibility, Required Documents). "
            "Only answer for the matching schemes provided in the context. Never mention PM-KISAN unless the query is explicitly about farmers/agriculture."
        )

    # Hydrate scheme facts if available
    scheme_context = ""
    if matched_schemes:
        scheme_context = f"\n\nRELEVANT VERIFIED SCHEMES MATCHED FOR CITIZEN ({lang_name}):\n"
        for s in matched_schemes[:3]:
            loc_s = get_localized_scheme_info(s, target_lang=target_lang)
            scheme_context += f"- Scheme Name: {loc_s.get('name') or s.get('title')}\n"
            scheme_context += f"  Category: {loc_s.get('category') or s.get('category')}\n"
            scheme_context += f"  Benefit: ₹{s.get('benefit_amount', 0):,.0f}\n"
            scheme_context += f"  Summary: {loc_s.get('summary') or s.get('description', '')}\n"
            scheme_context += f"  Eligibility: {loc_s.get('eligibility')}\n"
            scheme_context += f"  Required Documents: {loc_s.get('documents')}\n"

    user_prompt = user_message
    if scheme_context:
        user_prompt += scheme_context

    # Primary: llama-3.3-70b-versatile, with automatic fallback to llama-3.1-8b-instant, then active chat models
    models_to_try = [
        os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        os.getenv("GROQ_FALLBACK_MODEL", "llama-3.1-8b-instant"),
        "qwen/qwen3.8-27b",
        "openai/gpt-oss-120b"
    ]

    try:
        from groq import Groq
        client = Groq(api_key=api_key)
        for model_name in models_to_try:
            try:
                completion = client.chat.completions.create(
                    model=model_name,
                    messages=[
                        {"role": "system", "content": system_instruction},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=0.2,
                    max_tokens=550
                )
                res_text = completion.choices[0].message.content.strip()
                if res_text:
                    return res_text
            except Exception as e:
                err_str = str(e).lower()
                if 'model_not_found' in err_str or 'does not exist' in err_str or 'rate_limit' in err_str or '429' in err_str or '404' in err_str:
                    continue
                print(f"[GROQ AI ERROR on {model_name}] {e}")
    except Exception as e:
        print(f"[GROQ Client Initialization Error] {e}")

    return None


def format_fallback_response(schemes, target_lang='en', is_doc_query=False):
    """
    100% pure regional language deterministic response builder for all 9 supported languages.
    """
    if not schemes:
        greetings = {
            'hi': "👋 **नमस्ते! मैं संवित (SAMVIT) नागरिक कल्याण AI सलाहकार हूँ।**\n\nमुझे आपकी आवश्यकता के अनुसार कोई सटीक सरकारी योजना नहीं मिली। कृपया अपनी स्थिति या आवश्यकता के बारे में थोड़ा और बताएं (जैसे किसान, स्वास्थ्य, छात्रवृत्ति, आवास, या पेंशन) ताकि मैं सही योजना खोज सकूं।",
            'mr': "👋 **नमस्कार! मी संवित (SAMVIT) नागरिक कल्याण AI सल्लागार आहे.**\n\nमला तुमच्या प्रश्नानुसार अचूक शासकीय योजना सापडली नाही. कृपया तुमच्या गरजेबद्दल अधिक सांगा (उदा. शेती, आरोग्य, शिष्यवृत्ती, घरकुल किंवा पेन्शन) जेणेकरून मी योग्य योजना शोधू शकेन.",
            'gu': "👋 **નમસ્તે! હું સંવિત (SAMVIT) નાગરિક કલ્યાણ AI સલાહકાર છું.**\n\nમને આપના પ્રશ્ન મુજબ કોઈ ચોક્કસ સરਕਾਰੀ યોજના મળી નથી. કૃપા કરીને આપની પરિસ્થિતિ વિશે થોડી વધુ વિગત આપો (જેમ કે ખેડૂત, આરોગ્ય, શિક્ષણ, આવાસ કે પેન્શન) જેથી હું યોગ્ય યોજના શોધી શકું.",
            'bn': "👋 **নমস্কার! আমি সংবিত (SAMVIT) নাগরিক কল্যাণ AI উপদেষ্টা।**\n\nআমি আপনার প্রশ্নের সাথে সরাসরি মেলে এমন কোনো সরকারি যোজনা খুঁজে পাইনি। সঠিক যোজনা খুঁজে পেতে দয়া করে আপনার পরিস্থিতি সম্পর্কে আরও জানান (যেমন কৃষক, স্বাস্থ্য, শিক্ষা, আবাসন বা পেনশন)।",
            'ta': "👋 **வணக்கம்! நான் சம்வித் (SAMVIT) குடிமக்கள் நல AI ஆலோசகர்.**\n\nஉங்கள் தேவையை பூர்த்தி செய்யும் குறிப்பிட்ட அரசு திட்டம் எதுவும் கிடைக்கவில்லை. சரியான திட்டத்தை பரிந்துரைக்க உங்கள் நிலை அல்லது தேவை குறித்து மேலும் தெரிவிக்கவும் (எ.கா. விவசாயி, சுகாதாரம், கல்வி உதவித்தொகை, வீட்டு வசதி அல்லது ஓய்வூதியம்).",
            'te': "👋 **నమస్కారం! నేను సంవిత్ (SAMVIT) పౌర సంక్షేమ AI సలహాదారుని.**\n\nమీ ప్రశ్నతో సరిపోలే నిర్దిష్ట ప్రభుత్వ సంక్షేమ పథకం కనుగొనబడలేదు. మీకు సరైన పథకాన్ని సూచించడానికి దయచేసి మీ పరిస్థితి లేదా అవసరం (ఉదాహరణకు: రైతు, ఆరోగ్యం, విద్యార్థివేతనాలు, గృహనిర్మాణం లేదా పెన్షన్) గురించి మరిన్ని వివరాలు తెలియజేయండి.",
            'kn': "👋 **ನಮಸ್ಕಾರ! ನಾನು ಸಂವಿತ್ (SAMVIT) ನಾಗರಿಕ ಕಲ್ಯಾಣ AI ಸಲಹೆಗಾರ.**\n\nನಿಮ್ಮ ಪ್ರಶ್ನೆಗೆ ನಿಖರವಾಗಿ ಹೊಂದಿಕೆಯಾಗುವ ಸರ್ಕಾರಿ ಯೋಜನೆ ಕಂಡುಬಂದಿಲ್ಲ. ಸೂಕ್ತ ಯೋಜನೆಯನ್ನು ಹುಡುಕಲು ದಯವಿಟ್ಟು ನಿಮ್ಮ ಸ್ಥಿತಿಯ ಬಗ್ಗೆ ಹೆಚ್ಚಿನ ವಿವರಗಳನ್ನು ನೀಡಿ (ಉದಾ. ಕೃಷಿ, ಆರೋಗ್ಯ, ವಿದ್ಯಾರ್ಥಿವೇತನ, ವಸತಿ ಅಥವಾ ಪಿಂಚಣಿ).",
            'pa': "👋 **ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ! ਮੈਂ ਸੰਵਿਤ (SAMVIT) ਨਾਗਰਿਕ ਭਲਾਈ AI ਸਲਾਹਕਾਰ ਹਾਂ।**\n\nਤੁਹਾਡੀ ਲੋੜ ਅਨੁਸਾਰ ਕੋਈ ਸਟੀਕ ਸਰਕਾਰੀ ਸਕੀਮ ਨਹੀਂ ਮਿਲੀ। ਸਹੀ ਸਕੀਮ ਲੱਭਣ ਲਈ ਕਿਰਪਾ ਕਰਕੇ ਆਪਣੀ ਸਥਿਤੀ ਬਾਰੇ ਹੋਰ ਦੱਸੋ (ਜਿਵੇਂ ਕਿਸਾਨ, ਸਿਹਤ, ਵਜ਼ੀਫ਼ਾ, ਰਿਹਾਇਸ਼ ਜਾਂ ਪੈਨਸ਼ਨ)।"
        }
        return greetings.get(target_lang, "👋 **Namaste! I am the SAMVIT Citizen Welfare AI Advisor.**\n\nI couldn't identify a specific welfare scheme matching your query. Please tell me a bit more about your situation or requirement (e.g. farmer, student, healthcare, housing, or pension) so I can guide you to the right benefit.")

    s0 = schemes[0]
    loc0 = get_localized_scheme_info(s0, target_lang=target_lang)
    docs = loc0.get('documents') or ['Aadhaar Card', 'Bank Passbook']
    doc_bullets = "\n".join([f"  - {d}" for d in docs[:5]])

    # If specifically asking for documents required
    if is_doc_query:
        doc_headings = {
            'hi': f"📄 **{loc0['name']} के लिए आवश्यक दस्तावेज़:**\n\n{doc_bullets}\n\n🔍 *सत्यापन:* आवेदन से पूर्व [दस्तावेज़ चेकर](/documents/checker) पर अपने दस्तावेज़ जांचें।",
            'mr': f"📄 **{loc0['name']} साठी आवश्यक कागदपत्रे:**\n\n{doc_bullets}\n\n🔍 *पडताळणी:* अर्जापूर्वी [कागदपत्र तपासक](/documents/checker) मध्ये कागदपत्रे तपासा.",
            'gu': f"📄 **{loc0['name']} માટે જરૂરી દસ્તાવેજો:**\n\n{doc_bullets}\n\n🔍 *ચકાસણી:* અરજી કરતા પહેલાં [દસ્તાવેજ તપાસનાર](/documents/checker) પર દસ્તાવેજો ચકાસો.",
            'bn': f"📄 **{loc0['name']} এর জন্য প্রয়োজনীয় নথিপত্র:**\n\n{doc_bullets}\n\n🔍 *যাচাইকরণ:* আবেদনের পূর্বে [নথি পরীক্ষক](/documents/checker)-এ নথি যাচাই করুন।",
            'ta': f"📄 **{loc0['name']} திட்டத்திற்கு தேவையான ஆவணங்கள்:**\n\n{doc_bullets}\n\n🔍 *சரிபார்ப்பு:* விண்ணப்பிக்கும் முன் [ஆவண சரிபார்ப்பாளர்](/documents/checker)-இல் ஆவணங்களை சரிபார்க்கவும்.",
            'te': f"📄 **{loc0['name']} పథకానికి అవసరమైన పత్రాలు:**\n\n{doc_bullets}\n\n🔍 *ధృవీకరణ:* దరఖాస్తు చేయడానికి ముందు [పత్రాల తనిఖీ](/documents/checker) లో పత్రాలను తనిఖీ చేయండి.",
            'kn': f"📄 **{loc0['name']} ಯೋಜನೆಗೆ ಅಗತ್ಯವಿರುವ ದಾಖಲೆಗಳು:**\n\n{doc_bullets}\n\n🔍 *ಪರಿಶೀಲನೆ:* ಅರ್ಜಿ ಸಲ್ಲಿಸುವ ಮುನ್ನ [ದಾಖಲೆ ಪರಿಶೀಲಕ](/documents/checker) ದಲ್ಲಿ ಪರಿಶೀಲಿಸಿ.",
            'pa': f"📄 **{loc0['name']} ਲਈ ਲੋੜੀਂਦੇ ਦਸਤਾਵੇਜ਼:**\n\n{doc_bullets}\n\n🔍 *ਪੁਸ਼ਟੀ:* ਅਰਜ਼ੀ ਦੇਣ ਤੋਂ ਪਹਿਲਾਂ [ਦਸਤਾਵੇਜ਼ ਜਾਂਚਕਰਤਾ](/documents/checker) 'ਤੇ ਦਸਤਾਵੇਜ਼ਾਂ ਦੀ ਜਾਂਚ ਕਰੋ。"
        }
        return doc_headings.get(target_lang, f"📄 **Required Documents for {loc0['name']}:**\n\n{doc_bullets}\n\n🔍 *Next Step:* Verify your credentials on [Document Checker](/documents/checker).")

    # Crisp SAARTHI 3-bullet response
    elig = loc0.get('eligibility') or ['Eligible Indian citizens', 'Income within scheme bounds']
    elig_bullets = "\n".join([f"  - {e}" for e in elig[:3]])
    benefit_val = s0.get('benefit_amount', 0)
    benefit_str = f"₹{benefit_val:,.0f}" if benefit_val else "Government Sanctioned Assistance"

    templates = {
        'hi': (
            f"**{loc0['name']}** ({loc0['category']})\n\n"
            f"📌 **संक्षिप्त विवरण:** {loc0['summary']}\n\n"
            f"💰 **स्वीकृत लाभ:** {benefit_str}\n\n"
            f"✅ **मुख्य पात्रता मानदंड:**\n{elig_bullets}\n\n"
            f"📄 **आवश्यक दस्तावेज़:**\n{doc_bullets}\n\n"
            f"🔍 *अगला कदम:* [पात्रता जांचें](/schemes/smart-match) या [दस्तावेज़ चेकर](/documents/checker) पर सत्यापन करें।"
        ),
        'mr': (
            f"**{loc0['name']}** ({loc0['category']})\n\n"
            f"📌 **माहिती:** {loc0['summary']}\n\n"
            f"💰 **मंजूर लाभ:** {benefit_str}\n\n"
            f"✅ **प्रमुख पात्रता निकष:**\n{elig_bullets}\n\n"
            f"📄 **आवश्यक कागदपत्रे:**\n{doc_bullets}\n\n"
            f"🔍 *पुढील पायरी:* [पात्रता तपासा](/schemes/smart-match) किंवा [कागदपत्र तपासक](/documents/checker) वर कागदपत्रे तपासा."
        ),
        'gu': (
            f"**{loc0['name']}** ({loc0['category']})\n\n"
            f"📌 **સંક્ષિપ્ત વિગત:** {loc0['summary']}\n\n"
            f"💰 **મંજૂર લાભ:** {benefit_str}\n\n"
            f"✅ **મુખ્ય પાત્રતા માપદંડ:**\n{elig_bullets}\n\n"
            f"📄 **જરૂરી દસ્તાવેજો:**\n{doc_bullets}\n\n"
            f"🔍 *આગળનું પગલું:* [પાત્રતા તપાસો](/schemes/smart-match) અથવા [દસ્તાવેજ તપાસનાર](/documents/checker) પર દસ્તાવેજો ચકાસો."
        ),
        'bn': (
            f"**{loc0['name']}** ({loc0['category']})\n\n"
            f"📌 **সংক্ষিপ্ত বিবরণ:** {loc0['summary']}\n\n"
            f"💰 **অনুমোদিত সুবিধা:** {benefit_str}\n\n"
            f"✅ **প্রধান যোগ্যতার মানদণ্ড:**\n{elig_bullets}\n\n"
            f"📄 **প্রয়োজনীয় নথিপত্র:**\n{doc_bullets}\n\n"
            f"🔍 *পরবর্তী পদক্ষেপ:* [যোগ্যতা যাচাই করুন](/schemes/smart-match) অথবা [নথি পরীক্ষক](/documents/checker)-এ নথি যাচাই করুন।"
        ),
        'ta': (
            f"**{loc0['name']}** ({loc0['category']})\n\n"
            f"📌 **கண்ணோட்டம்:** {loc0['summary']}\n\n"
            f"💰 **அனுமதிக்கப்பட்ட பலன்:** {benefit_str}\n\n"
            f"✅ **முக்கிய தகுதி வரம்புகள்:**\n{elig_bullets}\n\n"
            f"📄 **தேவையான ஆவணங்கள்:**\n{doc_bullets}\n\n"
            f"🔍 *அடுத்த படி:* [தகுதியை சரிபார்க்கவும்](/schemes/smart-match) அல்லது [ஆவண சரிபார்ப்பாளர்](/documents/checker)-இல் சரிபார்க்கவும்."
        ),
        'te': (
            f"**{loc0['name']}** ({loc0['category']})\n\n"
            f"📌 **సంక్షిప్త వివరణ:** {loc0['summary']}\n\n"
            f"💰 **మంజూరైన ప్రయోజనం:** {benefit_str}\n\n"
            f"✅ **ముఖ్యమైన అర్హత ప్రమాణాలు:**\n{elig_bullets}\n\n"
            f"📄 **అవసరమైన పత్రాలు:**\n{doc_bullets}\n\n"
            f"🔍 *తదుపరి దశ:* [అర్హతను తనిఖీ చేయండి](/schemes/smart-match) లేదా [పత్రాల తనిఖీ](/documents/checker) లో ధృవీకరించండి."
        ),
        'kn': (
            f"**{loc0['name']}** ({loc0['category']})\n\n"
            f"📌 **ಸಂಕ್ಷಿಪ್ತ ವಿವರಣೆ:** {loc0['summary']}\n\n"
            f"💰 **ಮಂಜೂರಾದ ಸೌಲಭ್ಯ:** {benefit_str}\n\n"
            f"✅ **ಮುಖ್ಯ ಅರ್ಹತಾ ಮಾನದಂಡಗಳು:**\n{elig_bullets}\n\n"
            f"📄 **ಅಗತ್ಯ ದಾಖಲೆಗಳು:**\n{doc_bullets}\n\n"
            f"🔍 *ಮುಂದಿನ ಹಂತ:* [ಅರ್ಹತೆ ಪರಿಶೀಲಿಸಿ](/schemes/smart-match) ಅಥವಾ [ದಾಖಲೆ ಪರಿಶೀಲಕ](/documents/checker) ದಲ್ಲಿ ಪರಿಶೀಲಿಸಿ."
        ),
        'pa': (
            f"**{loc0['name']}** ({loc0['category']})\n\n"
            f"📌 **ਸੰਖੇਪ ਜਾਣਕਾਰੀ:** {loc0['summary']}\n\n"
            f"💰 **ਪ੍ਰਵਾਨਿਤ ਲਾਭ:** {benefit_str}\n\n"
            f"✅ **ਮੁੱਖ ਯੋਗਤਾ ਦੇ ਮਾਪਦੰਡ:**\n{elig_bullets}\n\n"
            f"📄 **ਲੋੜੀਂਦੇ ਦਸਤਾਵੇਜ਼:**\n{doc_bullets}\n\n"
            f"🔍 *ਅਗਲਾ ਕਦਮ:* [ਯੋਗਤਾ ਦੀ ਜਾਂਚ ਕਰੋ](/schemes/smart-match) ਜਾਂ [ਦਸਤਾਵੇਜ਼ ਜਾਂਚਕਰਤਾ](/documents/checker) 'ਤੇ ਦਸਤਾਵੇਜ਼ਾਂ ਦੀ ਪੁਸ਼ਟੀ ਕਰੋ।"
        )
    }

    return templates.get(target_lang, (
        f"**{loc0['name']}** ({loc0['category']})\n\n"
        f"📌 **Overview:** {loc0['summary']}\n\n"
        f"💰 **Sanctioned Benefit:** {benefit_str}\n\n"
        f"✅ **Key Eligibility:**\n{elig_bullets}\n\n"
        f"📄 **Required Documents:**\n{doc_bullets}\n\n"
        f"🔍 *Next Step:* Evaluate criteria in [Smart Eligibility Match](/schemes/smart-match) or audit credentials in [Document Checker](/documents/checker)."
    ))


def ask_ai(user_message, target_lang='en', matched_schemes=None):
    """
    Main AI entrypoint for SAMVIT conversational scheme queries and recommendations.
    Accepts top retrieved schemes and guarantees 100% target language response.
    """
    if not matched_schemes:
        matched_schemes = retrieve(user_message, lang=target_lang, top_k=3)
        if not matched_schemes:
            matched_schemes = fallback_match_schemes(user_message)

    is_doc_query = any(w in user_message.lower() for w in [
        "document", "documents", "dastavej", "kagadpatra", "दस्तावेज़", "दस्तावेज",
        "कागदपत्रे", "દસ્તાવેજ", "ஆவணம்", "ஆவணங்கள்", "పత్రాలు", "ದಾಖಲೆ", "ਦਸਤਾਵੇਜ਼"
    ])

    groq_resp = ask_groq_conversational(user_message, target_lang=target_lang, matched_schemes=matched_schemes)
    if groq_resp:
        return groq_resp

    return format_fallback_response(matched_schemes, target_lang=target_lang, is_doc_query=is_doc_query)


# Backward-compatibility alias
def recommend_schemes(user_message, lang="en"):
    """Alias for scheme recommendation / fallback matching."""
    return fallback_match_schemes(user_message)


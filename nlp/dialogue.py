"""
Conversational scheme-guidance engine.

SAARTHI should talk like a helpful assistant: identify matching
schemes, ask only the eligibility questions that exist in the
knowledge base (one or two at a time), then explain the result,
documents, and how to apply — never invent government facts.
"""

from __future__ import annotations

import json
import os
import re

from rag.retriever import retrieve, get_by_id, get_by_category, load_schemes
from nlp.language_utils import classify_category_hint

FLOWS_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "knowledge_base",
    "eligibility_flows.json",
)

YES_WORDS = {
    "yes", "y", "yeah", "yep", "haan", "han", "ha", "haa", "haanji",
    "हां", "हाँ", "होय", "हो", "ho", "hoy", "hoo", "sahi", "theek",
    "thik", "barobar", "correct", "true", "ok", "okay", "ji",
}
NO_WORDS = {
    "no", "n", "nope", "nah", "nahi", "nahin", "naahi", "nako",
    "नहीं", "नाही", "na", "never",
}

T = {
    "en": {
        "found": "I found {n} government scheme(s) that may match what you asked:\n\n{list}\n\nI'll ask a few questions using the official eligibility criteria we have — only what is needed — to see whether you may qualify.",
        "start_focus": "Let's start with {name}, which looks like the closest match.",
        "also_others": "We can look at the others after this if you want.",
        "no_match": "I couldn't find a matching scheme in my knowledge base yet. Could you tell me a bit more — for example whether you are a farmer, student, looking for housing or health cover, or the scheme name?",
        "eligible": "Based on your answers, you appear to meet the basic eligibility checks we have for {name}. Please verify the latest official criteria before applying — rules can change.",
        "not_eligible": "Based on your answers, you may not meet all of the recorded criteria for {name} right now.",
        "partial": "I don't have a full yes/no checklist for {name} in my knowledge base, so I cannot confirm eligibility. Here is what the official criteria on record say.",
        "reason_fail": "This is because your answer did not match a required condition: {q}",
        "criteria_header": "Official eligibility on record:",
        "excluded_header": "Who is typically not eligible:",
        "docs_header": "Documents typically required:",
        "apply_header": "How to apply:",
        "source_header": "Official source (please use this, not a third-party site):",
        "helpline": "Helpline: {h}",
        "unavailable": "I don't have that specific detail in my knowledge base. Please check the official source rather than relying on an estimate.",
        "next_scheme": "If you want, we can check another matching scheme next.",
        "greeting": "Namaste. I can help you find government schemes and check eligibility from our official records. Tell me what you need in your own words — farming, studies, housing, health, or a scheme name.",
        "docs_for": "Here are the documents listed for {name}:",
        "apply_for": "Here is how to apply for {name}, according to our records:",
        "which_first": "Which of these would you like me to check first? You can name the scheme, or say yes to start with {name}.",
        "clarify_yes_no": "Please answer yes or no, in your own words if that's easier.",
        "switched": "Okay, let's look at {name}.",
        "ask_q": "{q}",
        "progress": "(Question {i} of {n})",
        "category_intro": "Here are the {cat} schemes I have on record:",
    },
    "hi": {
        "found": "आपकी बात से मिलती-जुलती {n} सरकारी योजना(एं) मिलीं:\n\n{list}\n\nआधिकारिक पात्रता शर्तों के आधार पर मैं कुछ सवाल पूछूंगा — केवल वही जो ज़रूरी हैं — ताकि समझ सकें कि आप पात्र हो सकते हैं या नहीं।",
        "start_focus": "चलिए पहले {name} से शुरू करते हैं, यह आपके सवाल से सबसे करीब लगती है।",
        "also_others": "अगर चाहें तो बाद में बाकी योजनाएं भी देख सकते हैं।",
        "no_match": "मेरे ज्ञान-आधार में अभी कोई मिलती-जुलती योजना नहीं मिली। कृपया थोड़ा और बताएं — जैसे आप किसान, छात्र हैं, आवास या स्वास्थ्य कवर चाहिए, या योजना का नाम।",
        "eligible": "आपके जवाबों के आधार पर, {name} की जो बुनियादी पात्रता जांच हमारे पास है, आप उसे पूरा करते दिखते हैं। आवेदन से पहले आधिकारिक पोर्टल पर नवीनतम शर्तें ज़रूर देख लें — नियम बदल सकते हैं।",
        "not_eligible": "आपके जवाबों के आधार पर, हो सकता है आप अभी {name} की सभी दर्ज शर्तें पूरी न करते हों।",
        "partial": "{name} के लिए मेरे ज्ञान-आधार में पूरी हां/नहीं जांच सूची नहीं है, इसलिए मैं पात्रता की पुष्टि नहीं कर सकता। रिकॉर्ड पर जो आधिकारिक शर्तें हैं, वे ये हैं।",
        "reason_fail": "कारण: आपका जवाब इस आवश्यक शर्त से मेल नहीं खाता: {q}",
        "criteria_header": "रिकॉर्ड पर आधिकारिक पात्रता:",
        "excluded_header": "आमतौर पर कौन पात्र नहीं होता:",
        "docs_header": "आमतौर पर आवश्यक दस्तावेज़:",
        "apply_header": "आवेदन कैसे करें:",
        "source_header": "आधिकारिक स्रोत (कृपया इसी का उपयोग करें):",
        "helpline": "हेल्पलाइन: {h}",
        "unavailable": "यह जानकारी मेरे ज्ञान-आधार में नहीं है। अनुमान लगाने के बजाय आधिकारिक स्रोत देखें।",
        "next_scheme": "अगर चाहें तो आगे किसी और मिलती योजना की जांच कर सकते हैं।",
        "greeting": "नमस्ते। मैं सरकारी योजनाएं खोजने और हमारे आधिकारिक रिकॉर्ड से पात्रता समझने में मदद कर सकता हूं। अपनी बात अपने शब्दों में बताएं — खेती, पढ़ाई, आवास, स्वास्थ्य, या योजना का नाम।",
        "docs_for": "{name} के लिए रिकॉर्ड पर ये दस्तावेज़ हैं:",
        "apply_for": "{name} के लिए आवेदन का तरीका, हमारे रिकॉर्ड के अनुसार:",
        "which_first": "इनमें से पहले किसकी जांच करूं? योजना का नाम बताएं, या {name} से शुरू करने के लिए हां कहें।",
        "clarify_yes_no": "कृपया हां या नहीं में जवाब दें — अपने शब्दों में भी चल जाएगा।",
        "switched": "ठीक है, चलिए {name} देखते हैं।",
        "ask_q": "{q}",
        "progress": "(सवाल {i} / {n})",
        "category_intro": "रिकॉर्ड पर ये {cat} योजनाएं हैं:",
    },
    "mr": {
        "found": "तुमच्या प्रश्नाशी जुळणाऱ्या {n} सरकारी योजना सापडल्या:\n\n{list}\n\nअधिकृत पात्रता निकषांनुसार मी काही प्रश्न विचारेन — फक्त जे आवश्यक आहेत — जेणेकरून तुम्ही पात्र असू शकता का ते समजेल.",
        "start_focus": "चला {name} पासून सुरुवात करूया; ही तुमच्या प्रश्नाशी सर्वात जवळची वाटते.",
        "also_others": "हवी असल्यास नंतर इतर योजनाही पाहू शकतो.",
        "no_match": "माझ्या ज्ञान-आधारात अजून जुळणारी योजना सापडली नाही. कृपया थोडे अधिक सांगा — शेतकरी, विद्यार्थी, घर, आरोग्य, किंवा योजनेचे नाव.",
        "eligible": "तुमच्या उत्तरांनुसार, {name} साठी आमच्याकडे असलेल्या मूलभूत पात्रता तपासण्या तुम्ही पूर्ण करता असे दिसते. अर्ज करण्यापूर्वी अधिकृत पोर्टलवरील नवीनतम अटी तपासा — नियम बदलू शकतात.",
        "not_eligible": "तुमच्या उत्तरांनुसार, तुम्ही सध्या {name} च्या सर्व नोंदलेल्या अटी पूर्ण करत नसाल.",
        "partial": "{name} साठी माझ्या ज्ञान-आधारात पूर्ण होय/नाही यादी नाही, म्हणून पात्रता निश्चित सांगता येणार नाही. नोंदीतील अधिकृत निकष हे आहेत.",
        "reason_fail": "कारण: तुमचे उत्तर या आवश्यक अटीशी जुळत नाही: {q}",
        "criteria_header": "नोंदीतील अधिकृत पात्रता:",
        "excluded_header": "साधारणपणे कोण पात्र नसते:",
        "docs_header": "साधारणपणे लागणारी कागदपत्रे:",
        "apply_header": "अर्ज कसा करावा:",
        "source_header": "अधिकृत स्रोत (कृपया हाच वापरा):",
        "helpline": "हेल्पलाइन: {h}",
        "unavailable": "ही माहिती माझ्या ज्ञान-आधारात नाही. अंदाज न करता अधिकृत स्रोत तपासा.",
        "next_scheme": "हवे असल्यास पुढे दुसरी जुळणारी योजना तपासू.",
        "greeting": "नमस्कार. सरकारी योजना शोधण्यात आणि आमच्या अधिकृत नोंदींवरून पात्रता समजून घेण्यात मी मदत करू शकतो. तुमची गरज तुमच्या शब्दांत सांगा — शेती, शिक्षण, घर, आरोग्य, किंवा योजनेचे नाव.",
        "docs_for": "{name} साठी नोंदीत ही कागदपत्रे आहेत:",
        "apply_for": "{name} साठी अर्ज कसा करावा, आमच्या नोंदींनुसार:",
        "which_first": "यापैकी प्रथम कोणती तपासू? योजनेचे नाव सांगा, किंवा {name} ने सुरू करण्यासाठी होय म्हणा.",
        "clarify_yes_no": "कृपया होय किंवा नाही असे उत्तर द्या — तुमच्या शब्दांतही चालेल.",
        "switched": "ठीक आहे, चला {name} पाहूया.",
        "ask_q": "{q}",
        "progress": "(प्रश्न {i} / {n})",
        "category_intro": "नोंदीत या {cat} योजना आहेत:",
    },
}

CAT_LABEL = {
    "en": {"farmer": "farmer", "student": "student", "women": "women & family",
           "health": "health", "housing": "housing"},
    "hi": {"farmer": "किसान", "student": "छात्र", "women": "महिला व परिवार",
           "health": "स्वास्थ्य", "housing": "आवास"},
    "mr": {"farmer": "शेतकरी", "student": "विद्यार्थी", "women": "महिला व कुटुंब",
           "health": "आरोग्य", "housing": "घर"},
}

DOC_HINTS = ("document", "documents", "paper", "papers", "dastawej", "dastavez",
             "kagad", "kagaj", "कागद", "दस्तावेज", "दस्तावेज़", "कागदपत्र")
APPLY_HINTS = ("apply", "application", "kaise apply", "aavedan", "arj",
               "आवेदन", "अर्ज", "कसे करावे", "कैसे करें")
ELIG_HINTS = ("eligib", "paatr", "patrata", "पात्र", "पात्रता")
GREET_HINTS = ("hello", "hi", "hey", "namaste", "namaskar", "नमस्ते", "नमस्कार")


def _tt(lang, key, **kwargs):
    block = T.get(lang, T["en"])
    return block.get(key, T["en"][key]).format(**kwargs)


def _loc(obj, lang):
    if isinstance(obj, dict):
        return obj.get(lang) or obj.get("en") or ""
    return obj or ""


def load_flows():
    with open(FLOWS_PATH, encoding="utf-8") as f:
        return json.load(f)


def _scheme_line(scheme, lang):
    name = _loc(scheme["name"], lang)
    summary = _loc(scheme["summary"], lang)
    return f"• {name} — {summary}"


def _name(scheme, lang):
    return _loc(scheme["name"], lang)


def parse_yes_no(text: str):
    lowered = (text or "").strip().lower()
    if not lowered:
        return None
    tokens = set(re.findall(r"[\w\u0900-\u097F']+", lowered))
    # Prefer explicit no over yes when both appear ("haan nahi")
    if tokens & NO_WORDS or any(w in lowered for w in ("nahi", "nahin", "नहीं", "नाही", "nako")):
        if tokens & YES_WORDS and ("nahi" not in lowered and "नहीं" not in text and "नाही" not in text):
            return "yes"
        return "no"
    if tokens & YES_WORDS:
        return "yes"
    # Short acknowledgements
    if lowered in YES_WORDS:
        return "yes"
    if lowered in NO_WORDS:
        return "no"
    return None


def classify_intent(message: str, category_button=None):
    if category_button:
        return "category"
    low = (message or "").lower()
    if not low.strip():
        return "empty"
    if any(h in low for h in GREET_HINTS) and len(low.split()) <= 4:
        return "greeting"
    if any(h in low for h in DOC_HINTS):
        return "documents"
    if any(h in low for h in APPLY_HINTS):
        return "apply"
    if any(h in low for h in ELIG_HINTS):
        return "eligibility"
    if classify_category_hint(message) or retrieve(message, top_k=1):
        return "search"
    return "search"


def _pick_named_scheme(message: str):
    """If the user names a scheme, return that record."""
    low = message.lower()
    best = None
    for s in load_schemes():
        for lang in ("en", "hi", "mr"):
            name = (s["name"].get(lang) or "").lower()
            sid = s["id"].replace("-", " ")
            if s["id"] in low or sid in low:
                return s
            # distinctive tokens from the English name
            if "pm-kisan" in low or "pm kisan" in low or "pmkisan" in low:
                if s["id"] == "pm-kisan":
                    return s
            if "mgnrega" in low or "manrega" in low or "nrega" in low:
                if s["id"] == "mgnrega":
                    return s
            if "ujjwala" in low or "ujjvala" in low:
                if s["id"] == "ujjwala":
                    return s
            if "sukanya" in low:
                if s["id"] == "sukanya-samriddhi":
                    return s
            if "pmay" in low or "awas" in low or "aawas" in low:
                if s["id"] == "pmay-g":
                    return s
            if "ayushman" in low or "pmjay" in low or "pm-jay" in low:
                if s["id"] == "pmjay":
                    return s
            if "scholarship" in low or "nsp" in low or "छात्रवृत्ति" in message or "शिष्यवृत्ती" in message:
                if s["id"] == "nsp-scholarships":
                    best = best or s
            if name and len(name) > 8 and name.split("(")[0].strip() in low:
                return s
    return best


def new_guide_state():
    return {
        "candidates": [],
        "focus_id": None,
        "q_index": 0,
        "pass": True,
        "failed_q": None,
        "awaiting": None,  # None | "yesno" | "pick"
        "mode": "idle",
    }


def _current_questions(conv):
    flows = load_flows()
    return flows.get(conv.get("focus_id") or "", [])


def _ask_current(conv, lang, prefix=""):
    questions = _current_questions(conv)
    idx = conv.get("q_index", 0)
    scheme = get_by_id(conv["focus_id"])
    if not questions:
        return _finish_partial(conv, lang, scheme)

    q = questions[idx]
    qtext = _loc(q["q"], lang)
    progress = _tt(lang, "progress", i=idx + 1, n=len(questions))
    body = (prefix + "\n\n" if prefix else "") + _tt(lang, "ask_q", q=qtext) + "\n" + progress
    conv["awaiting"] = "yesno"
    conv["mode"] = "guide"
    return {
        "reply_type": "conversation",
        "text": body,
        "show_yes_no": True,
        "schemes": [],
        "detail": None,
    }


def _format_result_body(lang, scheme, eligible, failed_q_text=None):
    name = _name(scheme, lang)
    if eligible is True:
        head = _tt(lang, "eligible", name=name)
    elif eligible is False:
        head = _tt(lang, "not_eligible", name=name)
        if failed_q_text:
            head += "\n\n" + _tt(lang, "reason_fail", q=failed_q_text)
    else:
        head = _tt(lang, "partial", name=name)

    lines = [head, "", _tt(lang, "criteria_header")]
    for item in scheme.get("eligibility", {}).get(lang) or scheme.get("eligibility", {}).get("en") or []:
        lines.append(f"• {item}")
    excluded = scheme.get("excluded", {}).get(lang) or scheme.get("excluded", {}).get("en") or []
    if excluded:
        lines.append("")
        lines.append(_tt(lang, "excluded_header"))
        for item in excluded:
            lines.append(f"• {item}")
    lines.append("")
    lines.append(_tt(lang, "docs_header"))
    for item in scheme.get("documents", {}).get(lang) or scheme.get("documents", {}).get("en") or []:
        lines.append(f"• {item}")
    lines.append("")
    lines.append(_tt(lang, "apply_header"))
    lines.append(_loc(scheme.get("how_to_apply", {}), lang) or _tt(lang, "unavailable"))
    lines.append("")
    lines.append(_tt(lang, "source_header"))
    lines.append(scheme.get("official_source") or _tt(lang, "unavailable"))
    if scheme.get("helpline"):
        lines.append(_tt(lang, "helpline", h=scheme["helpline"]))
    lines.append("")
    lines.append(_tt(lang, "next_scheme"))
    return "\n".join(lines)


def _detail_payload(scheme, lang):
    return {
        "id": scheme["id"],
        "category": scheme["category"],
        "name": _name(scheme, lang),
        "summary": _loc(scheme["summary"], lang),
        "eligibility": scheme["eligibility"].get(lang, scheme["eligibility"]["en"]),
        "excluded": scheme.get("excluded", {}).get(lang, scheme.get("excluded", {}).get("en", [])),
        "documents": scheme["documents"].get(lang, scheme["documents"]["en"]),
        "how_to_apply": _loc(scheme.get("how_to_apply", {}), lang),
        "official_source": scheme.get("official_source", ""),
        "helpline": scheme.get("helpline", ""),
    }


def _finish_pass_fail(conv, lang, scheme, eligible):
    failed = None
    if conv.get("failed_q"):
        failed = _loc(conv["failed_q"].get("q", {}), lang)
    conv["awaiting"] = None
    conv["mode"] = "idle"
    conv["focus_id"] = None
    conv["q_index"] = 0
    return {
        "reply_type": "conversation",
        "text": _format_result_body(lang, scheme, eligible, failed),
        "show_yes_no": False,
        "schemes": [],
        "detail": _detail_payload(scheme, lang),
        "eligible": eligible,
    }


def _finish_partial(conv, lang, scheme):
    conv["awaiting"] = None
    conv["mode"] = "idle"
    return {
        "reply_type": "conversation",
        "text": _format_result_body(lang, scheme, None),
        "show_yes_no": False,
        "schemes": [],
        "detail": _detail_payload(scheme, lang),
        "eligible": None,
    }


def start_guide_for_schemes(conv, schemes, lang, category_label=None):
    if not schemes:
        conv.update(new_guide_state())
        return {
            "reply_type": "conversation",
            "text": _tt(lang, "no_match"),
            "show_yes_no": False,
            "schemes": [],
            "detail": None,
        }

    conv["candidates"] = [s["id"] for s in schemes]
    conv["focus_id"] = schemes[0]["id"]
    conv["q_index"] = 0
    conv["pass"] = True
    conv["failed_q"] = None
    listing = "\n".join(_scheme_line(s, lang) for s in schemes)
    intro_key = "category_intro" if category_label else "found"
    if category_label:
        prefix = _tt(lang, intro_key, cat=category_label) + "\n\n" + listing
        prefix += "\n\n" + _tt(lang, "start_focus", name=_name(schemes[0], lang))
    else:
        prefix = _tt(lang, "found", n=len(schemes), list=listing)
        prefix += "\n\n" + _tt(lang, "start_focus", name=_name(schemes[0], lang))
    if len(schemes) > 1:
        prefix += " " + _tt(lang, "also_others")
    return _ask_current(conv, lang, prefix=prefix)


def _scheme_facts(scheme, lang, kind):
    name = _name(scheme, lang)
    if kind == "documents":
        lines = [_tt(lang, "docs_for", name=name)]
        for item in scheme["documents"].get(lang, scheme["documents"]["en"]):
            lines.append(f"• {item}")
        src = scheme.get("official_source")
        if src:
            lines.append("")
            lines.append(_tt(lang, "source_header"))
            lines.append(src)
        return "\n".join(lines)
    if kind == "apply":
        lines = [_tt(lang, "apply_for", name=name)]
        lines.append(_loc(scheme.get("how_to_apply", {}), lang) or _tt(lang, "unavailable"))
        src = scheme.get("official_source")
        if src:
            lines.append("")
            lines.append(_tt(lang, "source_header"))
            lines.append(src)
        return "\n".join(lines)
    return _format_result_body(lang, scheme, None)


def handle_turn(conv, message, lang, category_button=None):
    """Main conversational turn. Mutates conv guide fields. Returns a
    reply dict for /api/chat."""
    for key, default in new_guide_state().items():
        conv.setdefault(key, default)

    # If we are in a yes/no eligibility question, try to consume the answer
    # unless the user clearly started a new scheme search by name/category.
    named = _pick_named_scheme(message) if message else None
    yn = parse_yes_no(message) if message else None
    intent = classify_intent(message, category_button)

    if conv.get("awaiting") == "yesno" and yn and not (named and named["id"] != conv.get("focus_id")):
        return _answer_yes_no(conv, yn, lang)

    # User named a different scheme while we were asking questions
    if named and (conv.get("mode") != "guide" or (named["id"] != conv.get("focus_id") and yn is None)):
        if intent in ("documents", "apply"):
            return {
                "reply_type": "conversation",
                "text": _scheme_facts(named, lang, "documents" if intent == "documents" else "apply"),
                "show_yes_no": False,
                "schemes": [],
                "detail": _detail_payload(named, lang),
            }
        prefix = _tt(lang, "switched", name=_name(named, lang))
        conv["candidates"] = [named["id"]]
        conv["focus_id"] = named["id"]
        conv["q_index"] = 0
        conv["pass"] = True
        conv["failed_q"] = None
        return _ask_current(conv, lang, prefix=prefix)

    if intent == "greeting":
        return {
            "reply_type": "conversation",
            "text": _tt(lang, "greeting"),
            "show_yes_no": False,
            "schemes": [],
            "detail": None,
        }

    if intent == "empty":
        return {
            "reply_type": "conversation",
            "text": _tt(lang, "greeting"),
            "show_yes_no": False,
            "schemes": [],
            "detail": None,
        }

    if category_button:
        schemes = get_by_category(category_button)
        label = CAT_LABEL.get(lang, CAT_LABEL["en"]).get(category_button, category_button)
        return start_guide_for_schemes(conv, schemes, lang, category_label=label)

    # Mid-flow: only abandon the current question if the user clearly
    # started a new scheme request. Otherwise ask them to answer yes/no.
    if conv.get("awaiting") == "yesno" and yn is None:
        new_request = bool(
            named
            or classify_category_hint(message)
            and any(w in (message or "").lower() for w in (
                "yojana", "yojna", "scheme", "schemes", "योजना", "चाहिए", "havi", "pahije",
            ))
        )
        if not new_request:
            return {
                "reply_type": "conversation",
                "text": _tt(lang, "clarify_yes_no"),
                "show_yes_no": True,
                "schemes": [],
                "detail": None,
            }

    results = retrieve(message, lang=lang, top_k=3, category_hint=classify_category_hint(message))

    if intent in ("documents", "apply") and results:
        return {
            "reply_type": "conversation",
            "text": _scheme_facts(results[0], lang, "documents" if intent == "documents" else "apply"),
            "show_yes_no": False,
            "schemes": [],
            "detail": _detail_payload(results[0], lang),
        }

    return start_guide_for_schemes(conv, results, lang)


def _answer_yes_no(conv, given, lang):
    questions = _current_questions(conv)
    idx = conv.get("q_index", 0)
    scheme = get_by_id(conv.get("focus_id"))
    if not scheme or not questions or idx >= len(questions):
        conv["awaiting"] = None
        conv["mode"] = "idle"
        return {
            "reply_type": "conversation",
            "text": _tt(lang, "greeting"),
            "show_yes_no": False,
            "schemes": [],
            "detail": None,
        }

    expected = questions[idx]["expect"]
    if given != expected:
        conv["pass"] = False
        conv["failed_q"] = questions[idx]

    conv["q_index"] = idx + 1
    if conv["q_index"] >= len(questions):
        return _finish_pass_fail(conv, lang, scheme, bool(conv.get("pass", True)))
    return _ask_current(conv, lang)


# ---------------------------------------------------------------------
# Public re-exports for app.py.
#
# app.py keeps its own tested conversation/eligibility state machine
# (the separate /api/eligibility/start + /answer endpoints, and the
# confirm/disambiguate stages the frontend already renders) rather
# than switching to this module's self-contained handle_turn() loop,
# to avoid a simultaneous frontend rewrite. What app.py *does* reuse
# from here is the richer intent detection this module already has
# and the inline chat engine lacked: recognizing "what documents do I
# need" / "how do I apply" as their own intents at any point in the
# conversation, and letting the user switch to a different named
# scheme mid-conversation instead of only reacting to yes/no.
# ---------------------------------------------------------------------
pick_named_scheme = _pick_named_scheme
scheme_facts_text = _scheme_facts
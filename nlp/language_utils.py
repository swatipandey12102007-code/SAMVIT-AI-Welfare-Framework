"""
Language detection + informal-query normalization.
 
Rural, first-time smartphone users type the way they speak: mixed
scripts, transliterated Hindi/Marathi in Roman letters ("Mujhe farmer
scheme chahiye"), dropped punctuation, phonetic spelling, and
grammatically inflected forms ("किसानों के लिए", "शेतकऱ्यांसाठी",
"shetkaryansathi"). This module does four cheap, offline things:
 
1. detect_script(text)   -> 'devanagari' | 'latin' | 'mixed'
2. guess_language(text)  -> 'en' | 'hi' | 'mr'   (best-effort heuristic)
3. extract_keywords(text, lang) -> canonical keyword list used by the
   RAG retriever, stemmed + expanded via nlp.lexicon.
4. classify_category_hint(text) -> a cheap category signal based on
   *stems*, not whole-word dictionary lookups, so inflected/compound
   forms in any of the three scripts still route correctly.
 
We deliberately avoid a heavy downloaded language-ID model -- a small
curated Romanized-Hindi/Marathi function-word list, a light Devanagari
suffix stemmer, and stem-based (not whole-word) category matching are
enough for this assistant's scope (chatbot query routing, not
translation) and generalize far better than a fixed phrase list.
"""
 
from __future__ import annotations
 
import re
import unicodedata
 
from nlp.lexicon import expand_terms
 
DEVANAGARI_RANGE = (0x0900, 0x097F)
 
# ---------------------------------------------------------------------
# Script -> language ranges for the languages that use a *unique*
# Unicode block within SAARTHI's supported set (unlike Hindi/Marathi,
# which share Devanagari and need the word-list disambiguation below).
# Presence of any character in one of these ranges is a strong,
# unambiguous signal -- these blocks don't overlap each other or
# Devanagari, so a single hit is enough to call the language with high
# confidence (script-based typing/IME input, not romanization).
# ---------------------------------------------------------------------
SCRIPT_RANGES = {
    "gu": (0x0A80, 0x0AFF),  # Gujarati
    "pa": (0x0A00, 0x0A7F),  # Gurmukhi (Punjabi)
    "bn": (0x0980, 0x09FF),  # Bengali
    "ta": (0x0B80, 0x0BFF),  # Tamil
    "te": (0x0C00, 0x0C7F),  # Telugu
    "kn": (0x0C80, 0x0CFF),  # Kannada
    "ml": (0x0D00, 0x0D7F),  # Malayalam
    "ur": (0x0600, 0x06FF),  # Arabic block (Urdu's script in this app's scope)
}
ALL_SUPPORTED_LANGS = ("en", "hi", "mr", "gu", "bn", "ta", "te", "kn", "ml", "pa", "ur")
 
# Shared tokenizer pattern covering Latin/digits (\w) plus every Indic
# script block SAARTHI supports, INCLUDING each block's own combining
# vowel signs/matras (not just base consonants). Devanagari's matras
# happen to already sit inside \u0900-\u097F, which is why the
# original code "just worked" for Hindi/Marathi -- but plain \w does
# NOT reliably include the other scripts' combining marks, which
# fragmented tokens like Gujarati "યોજના" or Tamil "திட்டம்" into
# single-letter pieces at every matra. Listing each script's full
# block (not relying on \w) fixes that for all supported languages.
INDIC_TOKEN_PATTERN = (
    r"[\w"
    r"\u0900-\u097F"   # Devanagari (Hindi, Marathi)
    r"\u0A00-\u0A7F"   # Gurmukhi (Punjabi)
    r"\u0A80-\u0AFF"   # Gujarati
    r"\u0980-\u09FF"   # Bengali
    r"\u0B80-\u0BFF"   # Tamil
    r"\u0C00-\u0C7F"   # Telugu
    r"\u0C80-\u0CFF"   # Kannada
    r"\u0D00-\u0D7F"   # Malayalam
    r"\u0600-\u06FF\u0750-\u077F"  # Arabic block (Urdu)
    r"]+"
)
 
# ---------------------------------------------------------------------
# Category stems: deliberately *stems*, not whole dictionary words, so
# substring containment catches inflected/compound forms typed by real
# users -- "शेतकऱ्यांसाठी" (for farmers), "shetkaryansathi",
# "विद्यार्थ्यांसाठी", "kisano ke liye" all still match. This is the
# key generalization: we're not enumerating every phrase, we're
# matching the invariant root that survives Hindi/Marathi inflection.
# ---------------------------------------------------------------------
FARMER_STEMS = {
    "farm", "kisan", "kheti", "sheti", "shetkar", "krushi", "krishi", "khedut", "vivasayi", "raitu", "raita",
    "annadata", "खेत", "शेती", "शेतक", "किसान", "कृषि", "कृषी", "जमीन", "zameen", "ખેડૂત", "વિவசாயી", "விவசாயி", "రైతు", "ರೈತ", "ਕਿਸਾਨ", "কৃষক",
}
STUDENT_STEMS = {
    "student", "scholar", "vidyarth", "chatra", "shiksh", "padhai", "padhne", "education", "study", "college", "school",
    "shikshan", "विद्यार्थ", "छात्र", "शिक्षण", "शिक्ष", "शिक्षा", "शिष्यवृत्ती", "छात्रवृत्ति", "पढ़ाई", "स्कॉलरशिप",
    "શિષ્યવૃત્તિ", "શિક્ષણ", "கல்வி", "கல்வித்தொகை", "విద్యార్థి", "స్కాలర్‌షిప్", "ವಿದ್ಯಾರ್ಥಿವೇತನ", "ਸਕਾਲਰਸ਼ਿਪ", "ਵਿੱਦਿਆ",
}
WOMEN_STEMS = {
    "women", "mahila", "ladki", "beti", "kanya", "mulgi", "maternity", "ujjwala",
    "महिल", "स्त्री", "बेटी", "मुलगी", "कन्या", "महिला", "गैस", "उज्ज्वला",
}
HEALTH_STEMS = {
    "health", "hospital", "ilaj", "bimari", "swasthya", "aarogya", "medical", "ayushman", "pmjay", "pm-jay",
    "dawai", "operation", "इलाज", "अस्पताल", "स्वास्थ्य", "बीमारी", "आरोग्य", "दवाई", "दवा", "आयुष्मान",
    "மருத்துவம்", "சிகிச்சை", "ஆரோக்கியம்", "ఆరోగ్యం", "వైద్యం", "ಆರೋಗ್ಯ", "ਸਿਹਤ", "ਇਲਾਜ",
}
HOUSING_STEMS = {
    "house", "ghar", "gharkul", "makan", "awas", "aavas", "pucca", "kutcha", "pmay", "shelter",
    "मकान", "घर", "आवास", "गृह", "घरकुल", "வீடு", "இல்லம்", "ఇల్లు", "ಆವಾಸ", "ಮನೆ", "ਘਰ",
}
DISABILITY_STEMS = {
    "disab", "divyang", "viklang", "apang", "handicap", "wheelchair", "assistive", "udid", "adip", "igndps",
    "दिव्यांग", "अपंग", "विकलांग", "साधने", "उपकरण", "ஊனம்", "மாற்றுத்திறனாளி", "వికలాంగ", "ಅಂಗವಿಕಲ",
}
PENSION_STEMS = {
    "pension", "pensioner", "old age", "senior", "retirement", "atal", "apy", "sym", "ignoaps",
    "पेंशन", "पेन्शन", "वृद्धावस्था", "ஓய்வூதியம்", "పింఛను", "ಪಿಂಚಣಿ", "ਪੈਨਸ਼ਨ",
}
CATEGORY_STEMS = {
    "farmer": FARMER_STEMS,
    "student": STUDENT_STEMS,
    "women": WOMEN_STEMS,
    "health": HEALTH_STEMS,
    "housing": HOUSING_STEMS,
    "disability": DISABILITY_STEMS,
    "pension": PENSION_STEMS,
}
 
STOPWORDS_EN = {
    "a", "an", "the", "is", "are", "for", "of", "to", "in", "on", "and",
    "i", "me", "my", "want", "need", "please", "tell", "about", "do",
    "how", "what", "which", "can", "you", "give", "get",
}
 
# Common Devanagari inflectional/postposition suffixes for Hindi &
# Marathi. Stripping these turns "किसानों" -> "किसान",
# "शेतकऱ्यांसाठी" -> "शेतकर" (close enough to the "शेतक" stem used in
# scheme keywords), "विद्यार्थ्यांसाठी" -> "विद्यार्थ". This is a light
# rule-based stemmer, not a full morphological analyzer -- adequate for
# retrieval, not for generation. Longest suffixes are tried first so
# "यांसाठी" is stripped before the shorter "साठी" it contains.
_DEVANAGARI_SUFFIXES = sorted([
    "यांसाठी", "ांसाठी", "साठी", "करिता",
    "ों के लिए", "के लिए",
    "ांना", "ाला", "ासाठी", "मध्ये",
    "ों", "ाओं", "ाएं", "एं",
    "ना", "ने", "ला", "चा", "ची", "चे",
], key=len, reverse=True)
 
 
def _stem_devanagari_word(word: str) -> str:
    for suf in _DEVANAGARI_SUFFIXES:
        if len(word) > len(suf) + 2 and word.endswith(suf):
            return word[: -len(suf)]
    return word
 
 
def detect_script(text: str) -> str:
    has_deva = False
    has_latin = False
    for ch in text:
        cp = ord(ch)
        if DEVANAGARI_RANGE[0] <= cp <= DEVANAGARI_RANGE[1]:
            has_deva = True
        elif ch.isalpha() and unicodedata.name(ch, "").startswith("LATIN"):
            has_latin = True
    if has_deva and has_latin:
        return "mixed"
    if has_deva:
        return "devanagari"
    return "latin"
 
 
# ---------------------------------------------------------------------
# Romanized (Latin-script) Hindi/Marathi function-word lists.
#
# These are what let "mujhe kisan ke liye scheme chahiye" or "mala
# shetkaryansathi yojana havi aahe" be recognized as Hindi/Marathi
# instead of silently defaulting to English -- the #1 complaint with a
# short curated list is that it only covers a handful of textbook
# phrases and anything outside them falls through to "en". These lists
# are deliberately broad (common pronouns, copulas, question words,
# postpositions, verb forms) rather than exact phrases, so they
# generalize to queries never seen during development. A query is
# classified "en" only when it matches *none* of these -- i.e. English
# is the fallback, not the default assumption for Latin script.
# ---------------------------------------------------------------------
HINDI_ROMAN_WORDS = {
    # Common scheme-discovery wording. These prevent phrases such as
    # "main kisan yojanaye janna chahti hu" from falling back to English.
    "main", "mai", "mein", "hu", "houn", "janna", "jaanna", "jano",
    "janana", "yojanaye", "yojnaye", "yojanaen",
    "mujhe", "mujhko", "hume", "humein", "chahiye", "chahye", "chaiye",
    "hai", "hain", "hoon", "hun", "tha", "thi", "the", "thay",
    "karna", "karo", "kro", "krna", "kijiye", "dijiye", "dena", "batao",
    "bataiye", "bataye", "batayen",
    "kaunsi", "kaunsa", "konsi", "konsa", "kaun", "kya", "kyu", "kyun",
    "kaise", "kahan", "kab", "kitna", "kitni", "kitne",
    "mera", "meri", "mere", "hamara", "hamari", "hamare", "tumhara",
    "tumhari", "tumhare", "uska", "uski", "uske", "apna", "apni", "apne",
    "aap", "aapka", "aapki", "aapke", "tum", "hum", "woh", "wo", "yeh", "ye",
    "iske", "iska", "iski", "uske", "unka", "unki",
    "nahi", "nahin", "na", "mat",
    "sarkari", "yojana", "yojna", "paisa", "paise", "madad",
    "chahta", "chahti", "chahte", "chahungi", "chahunga", "milega", "milegi", "milenge",
    "liye", "ke", "ki", "ka", "ko", "se", "mein", "par", "wala", "waali",
    "kaunsi", "sakta", "sakti", "sakte", "haan", "han",
}
MARATHI_ROMAN_WORDS = {
    "mala", "amhala", "tumhala", "tyala", "tila", "amhi", "tumhi", "te",
    "mi", "tu",
    "kase", "kashi", "kasa", "kay", "kon", "konti", "konta", "kontya",
    "kadhi", "kuthe", "kiti",
    "aahe", "aahet", "hoto", "hote", "hoti", "asa", "asel",
    "sathi", "pahije", "havi", "hava", "have",
    "majha", "majhi", "majhe", "tumcha", "tumchi", "tumche",
    "aplya", "apla", "apli", "aple", "tyacha", "tyachi", "tyanchi",
    "karto", "karte", "kartat", "zala", "zali", "zale",
    "milel", "milte", "milto",
    "sarkari", "yojana", "yojna", "paisa", "paise", "madat",
    "nako", "nahi", "navhe",
    "cha", "chi", "che", "la", "madhe", "var", "made",
}
# Devanagari-script Marathi cues -- presence of these strongly signals
# Marathi even though the text is written in Devanagari (which is
# otherwise assumed Hindi by default).
ROMAN_LANGUAGE_WORDS = {
    "gu": {"hu", "chhu", "chu", "chhe", "mane", "maru", "mara", "mari", "tamne", "tame", "mate", "joie", "khedut", "kheduto", "yojana", "sarkari"},
    "bn": {"ami", "amar", "amake", "chai", "dorkar", "ache", "achhe", "krishok", "krishaker", "yojana", "sarkari", "sahayata", "taka"},
    "ta": {"naan", "enakku", "ennaku", "ungalukku", "venum", "vendum", "vivasayi", "vivasayigal", "thittam", "arasu", "udavi", "panam"},
    "te": {"nenu", "naaku", "mee", "meeku", "kavali", "kavaali", "raitu", "raitulu", "pathakam", "prabhutva", "sahayam", "dabbu"},
    "kn": {"nanu", "nanage", "nanna", "nimge", "beku", "raita", "raitaru", "yojane", "sahaya", "hana", "krushi"},
    "ml": {"njan", "enikku", "ente", "ningalkku", "venam", "undu", "undo", "karshakan", "karshakar", "padhathi", "sarkar", "sahayam", "panam"},
    "pa": {"mainu", "sanu", "tusi", "tuhanu", "chahida", "chahidi", "mere", "tera", "tuhada", "sadda", "kiven", "kithe"},
    "ur": {"aapko", "hamein", "aapka", "aapki", "paisay", "mujhe", "chahiye", "hain"},
}

MARATHI_DEVANAGARI_CUES = (
    "मी", "मला", "माझा", "माझी", "माझे", "आम्ही", "आम्हाला", "तुम्ही", "तुम्हाला",
    "शेतकरी", "शेतकऱ्य", "शेती", "कृषी", "साठी", "आहे", "आहेत", "हवी", "हवा", "हवे",
    "पाहिजे", "कोणती", "कोणता", "कोणते", "कशी", "कसा", "कसे", "काय", "कुठे", "किती",
    "मुलगी", "मुलगा", "घरकुल", "दाखला", "कागदपत्रे", "माहिती",
)
 
 
def _script_hit_counts(text: str) -> dict:
    """Character counts per SCRIPT_RANGES language, for text that may
    mix scripts (rare, but a pasted phrase can include stray Latin
    punctuation etc.). Used to pick the dominant non-Devanagari,
    non-Latin script when more than one is present."""
    counts = {lang: 0 for lang in SCRIPT_RANGES}
    for ch in text:
        cp = ord(ch)
        for lang, (lo, hi) in SCRIPT_RANGES.items():
            if lo <= cp <= hi:
                counts[lang] += 1
                break
    return counts
 
 
def guess_language_detailed(text: str):
    """Best-effort language guess plus a confidence flag.
 
    Returns (lang, confident):
    - Devanagari text: 'hi' or 'mr' (via Marathi-specific-cue check),
      always confident -- an actual script was typed.
    - Text in one of SCRIPT_RANGES' unique blocks (Gujarati, Bengali,
      Tamil, Telugu, Kannada, Malayalam, Gurmukhi, Arabic/Urdu):
      that language, always confident.
    - Latin script: classified against the Romanized Hindi/Marathi
      function-word lists. A hit is confident; falling through to
      'en' for lacking any recognized function word is NOT confident
      -- this is the "no real signal" case (e.g. a one-word reply)
      where the caller should prefer the conversation's/dropdown's
      current language instead of hard-switching to English.
    """
    if not text or not text.strip():
        return "en", False
 
    script = detect_script(text)
 
    if script in ("devanagari", "mixed") and any(
        DEVANAGARI_RANGE[0] <= ord(ch) <= DEVANAGARI_RANGE[1] for ch in text
    ):
        if any(w in text for w in MARATHI_DEVANAGARI_CUES):
            return "mr", True
        return "hi", True
 
    script_hits = _script_hit_counts(text)
    if any(script_hits.values()):
        best_lang = max(script_hits, key=script_hits.get)
        return best_lang, True
 
    lowered = text.lower()
    all_tokens = re.findall(r"[a-zA-Z']+", lowered)
    tokens = set(all_tokens)
 
    hi_hit_words = tokens & HINDI_ROMAN_WORDS
    mr_hit_words = tokens & MARATHI_ROMAN_WORDS
    hi_hits = len(hi_hit_words)
    mr_hits = len(mr_hit_words)

    # A handful of entries in HINDI_ROMAN_WORDS / MARATHI_ROMAN_WORDS are
    # spelled identically to ordinary English words ("main", "the",
    # "have", "made", ...). A genuine Romanized Hindi/Marathi message
    # normally carries several such cues together, but a plain English
    # sentence can innocently contain exactly ONE of these by pure
    # coincidence (e.g. "...if I have income..." previously matched
    # Marathi "have" and got answered in Marathi). So -- mirroring the
    # "distinctive word" rule already used below for Gujarati/Bengali/
    # etc. -- a single hit that is ONLY one of these ambiguous, real-
    # English-word entries is not enough on its own to call it
    # confident Hindi/Marathi; two or more hits (genuinely unlikely in
    # real English) still are, and so is one hit from any of the many
    # unambiguous entries (e.g. "chahiye", "yojana", "sathi").
    HI_AMBIGUOUS_WITH_ENGLISH = {"main", "the"}
    MR_AMBIGUOUS_WITH_ENGLISH = {"have", "made"}
    hi_confident_hit = hi_hits >= 2 or (hi_hits == 1 and not hi_hit_words <= HI_AMBIGUOUS_WITH_ENGLISH)
    mr_confident_hit = mr_hits >= 2 or (mr_hits == 1 and not mr_hit_words <= MR_AMBIGUOUS_WITH_ENGLISH)

    roman_scores = {lang: len(tokens & words) for lang, words in ROMAN_LANGUAGE_WORDS.items()}
    distinctive = {
        "gu": {"hu", "chu", "chhu", "chhe", "mane", "khedut"},
        "bn": {"ami", "amake", "dorkar", "krishok", "taka"},
        "ta": {"naan", "enakku", "ennaku", "venum", "vivasayi", "thittam"},
        "te": {"nenu", "naaku", "kavali", "raitu", "pathakam"},
        "kn": {"nanu", "nanage", "beku", "raita", "yojane"},
        "ml": {"njan", "enikku", "venam", "karshakan", "padhathi"},
        "pa": {"mainu", "sanu", "tusi", "tuhanu", "chahida", "chahidi"},
        "ur": {"aapko", "hamein", "paisay"},
    }
    best_roman_lang, best_roman_hits = max(roman_scores.items(), key=lambda kv: kv[1])
    if best_roman_lang in ("pa", "ur"):
        if tokens & distinctive.get(best_roman_lang, set()):
            return best_roman_lang, True
    elif best_roman_hits >= 2 or (best_roman_hits == 1 and tokens & distinctive.get(best_roman_lang, set())):
        return best_roman_lang, True

    if mr_hits > hi_hits and mr_confident_hit:
        return "mr", True
    if hi_confident_hit:
        return "hi", True
    # No Hindi/Marathi cue at all. A short Latin-script reply ("ok",
    # "theek", "haan" mistyped, a single word) genuinely carries no
    # reliable signal -- it's cheap for it to *coincidentally* contain
    # no listed Hindi/Marathi function word, so callers should treat it
    # as ambiguous and prefer conversation continuity (see app.py's
    # short-reply handling). But a longer Latin-script sentence with
    # multiple ordinary words and no Hindi/Marathi cues is a reliable,
    # confident signal of English -- otherwise a real English message
    # sent mid-Hindi/Marathi conversation could never switch the reply
    # language back, since "no evidence of Hindi/Marathi" would always
    # be reported as "no signal at all" regardless of sentence length.
    return "en", len(all_tokens) > 3
 
 
def guess_language(text: str) -> str:
    """Best-effort language code only (see guess_language_detailed for
    the confidence flag most callers should actually use)."""
    lang, _confident = guess_language_detailed(text)
    return lang
 
 
def extract_keywords(text: str, lang: str):
    """Pull out meaningful content words for retrieval: strip
    stopwords, lightly stem Devanagari tokens (so inflected forms
    reach the base keyword), then expand with the relatedness
    lexicon."""
    text_lower = text.lower()
    # split on whitespace/punctuation, keep every supported script's
    # tokens (see INDIC_TOKEN_PATTERN) plus Latin
    raw_tokens = re.findall(INDIC_TOKEN_PATTERN, text_lower)
    tokens = [t for t in raw_tokens if t not in STOPWORDS_EN and len(t) > 1]
 
    stemmed = []
    for tok in tokens:
        stemmed.append(tok)
        if detect_script(tok) == "devanagari":
            base = _stem_devanagari_word(tok)
            if base != tok:
                stemmed.append(base)
 
    # The relatedness lexicon (nlp.lexicon) only has data for hi/mr --
    # for every other supported language expand_terms() harmlessly
    # returns the tokens unchanged (no matching graph), so it's safe to
    # pass the real detected language straight through instead of
    # forcing an unrelated "hi" expansion.
    expanded = expand_terms(stemmed, lang)
    return expanded
 
 
def classify_category_hint(text: str):
    """Cheap intent hint used to boost the right scheme category
    before/alongside full RAG retrieval. Matches on *stems* via
    substring containment, so it generalizes to inflected/compound
    forms never explicitly listed rather than relying on a fixed
    phrase list."""
    lowered = text.lower()
    hay = lowered + " " + text  # covers both lowercased-Latin and raw Devanagari
    best_cat, best_hits = None, 0
    for cat, stems in CATEGORY_STEMS.items():
        hits = sum(1 for stem in stems if stem.lower() in hay)
        if hits > best_hits:
            best_cat, best_hits = cat, hits
    return best_cat
"""Best-effort local transliteration of Marathi typed with English letters."""

import logging
from unicodedata import normalize

import regex
from aksharamukha import transliterate

from modilipi_bot.indicxlit import model

logger = logging.getLogger(__name__)

DEVANAGARI = regex.compile(r"\p{Devanagari}")
ROMAN_WORD = regex.compile(r"[a-zāīūṭḍṇḷśṣṅṃṁṛ]+", regex.IGNORECASE)

# In this bot, "modi" refers to the script मोडी. The model prefers the surname मोदी.
SPELLINGS = {"modi": "मोडी", "dhanyavad": "धन्यवाद"}

# Informal spellings that need additional vowel or consonant hints in ITRANS
# when the model is unavailable.
_FALLBACK = {
    "prasad": "प्रसाद",
    "namaskar": "नमस्कार",
    "marathi": "मराठी",
    "shivaji": "शिवाजी",
    "maharaj": "महाराज",
    "patil": "पाटील",
    "majhe": "माझे",
    "nav": "नाव",
    "aahe": "आहे",
    "ahe": "आहे",
}

_DIACRITICS = str.maketrans(
    {
        "ā": "A",
        "ī": "I",
        "ū": "U",
        "ṭ": "T",
        "ḍ": "D",
        "ṇ": "N",
        "ḷ": "L",
        "ś": "sh",
        "ṣ": "Sh",
        "ṅ": "~N",
        "ṃ": "M",
        "ṁ": "M",
        "ṛ": "R^i",
    }
)


def _itrans(word: str) -> str:
    """Adapt casual Roman spelling to the case-sensitive ITRANS alphabet."""
    word = word.translate(_DIACRITICS).replace("ksh", "x").replace("zh", "jh")
    word = regex.sub("c(?!h)", "ch", word)
    word = regex.sub("n(?=[kgcjtdpb])", "M", word)
    word = regex.sub("(?<=[^aeiou])i$", "I", word)
    return regex.sub("(?<=[^aeiou])a$", "A", word)


def roman_to_marathi(text: str) -> str:
    """Predict each distinct word once per message, preserving spaces and punctuation."""
    text = normalize("NFC", text)
    words = dict.fromkeys(word.lower() for word in ROMAN_WORD.findall(text))
    spellings = SPELLINGS.copy()
    try:
        for word in words:
            if word in spellings or not word.isascii():
                continue
            if result := model().predict(word):
                spellings[word] = result
    except Exception as error:
        # Keep conversion available without logging private text or model inputs.
        logger.warning("IndicXlit unavailable (%s), using ITRANS", type(error).__name__)

    # Explicit diacritics, unusual tokens and failed predictions use a single
    # ITRANS request. Only words are passed in, since punctuation can be markup.
    spellings = _FALLBACK | spellings
    remaining = [word for word in words if word not in spellings]
    if remaining:
        phonetic = " ".join(map(_itrans, remaining))
        converted = transliterate.process("Itrans", "Devanagari", phonetic)
        for word, result in zip(remaining, converted.split(), strict=True):
            spellings[word] = result.removesuffix("्")
    return ROMAN_WORD.sub(lambda match: spellings[match[0].lower()], text)

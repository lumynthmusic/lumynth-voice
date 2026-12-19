import re

ARABIC_TO_PERSIAN = str.maketrans({
    "ي": "ی",
    "ى": "ی",
    "ك": "ک",
    "ۀ": "ه",
    "ؤ": "و",
    "إ": "ا",
    "أ": "ا",
    "ة": "ه",
})

HALF_SPACE = "\u200c"

PREFIX_PATTERNS = [
    (r"\bمی\s+(?=[آ-ی])", f"می{HALF_SPACE}"),
    (r"\bنمی\s+(?=[آ-ی])", f"نمی{HALF_SPACE}"),
]

SUFFIX_PATTERNS = [
    (r"(?<=[آ-ی])\s+(ها|هایی|هایم|هایت|هایش|تر|ترین|ام|ات|اش|ای)\b", rf"{HALF_SPACE}\1"),
]


def clean_persian_text(
    text: str,
    enable_half_space: bool = True,
    custom_dictionary: dict[str, str] | None = None,
) -> str:
    if not text:
        return ""

    text = text.translate(ARABIC_TO_PERSIAN)
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return ""

    if enable_half_space:
        for pattern, repl in PREFIX_PATTERNS:
            text = re.sub(pattern, repl, text)
        for pattern, repl in SUFFIX_PATTERNS:
            text = re.sub(pattern, repl, text)

    # Fix spacing around punctuation
    text = re.sub(r"\s+([،.!?؛:»)\]])", r"\1", text)
    text = re.sub(r"([«(\[])\s+", r"\1", text)

    if custom_dictionary:
        for wrong, right in custom_dictionary.items():
            text = text.replace(wrong, right)

    return text.strip()

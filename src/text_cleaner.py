import re

ARABIC_TO_PERSIAN = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک"})
HALF_SPACE = "\u200c"


def clean_persian_text(text, enable_half_space=True, custom_dictionary=None):
    text = re.sub(r"\s+", " ", text.translate(ARABIC_TO_PERSIAN)).strip()
    if enable_half_space:
        # Only high-confidence prefixes and plural forms; avoid attaching
        # standalone words such as "تر"، "ام"، "ای" indiscriminately.
        text = re.sub(r"\b(ن?می) +(?=[آ-ی])", r"\1" + HALF_SPACE, text)
        text = re.sub(r"(?<=[آ-ی]) +(ها|هایی|هایم|هایت|هایش)\b", HALF_SPACE + r"\1", text)
    text = re.sub(r"\s+([،.!?؛:»\)\]])", r"\1", text)
    text = re.sub(r"([«(\[])\s+", r"\1", text)
    for wrong, right in sorted((custom_dictionary or {}).items(), key=lambda x: -len(x[0])):
        if wrong:
            text = re.sub(r"(?<!\w)" + re.escape(wrong) + r"(?!\w)", lambda _: right, text)
    return text.strip()

"""Whisper multilingual language catalog (Cantonese requires large-v3 family)."""
LANGUAGES = dict(item.split(":", 1) for item in (
    "en:English|zh:Chinese|de:German|es:Spanish|ru:Russian|ko:Korean|fr:French|ja:Japanese|"
    "pt:Portuguese|tr:Turkish|pl:Polish|ca:Catalan|nl:Dutch|ar:Arabic|sv:Swedish|it:Italian|"
    "id:Indonesian|hi:Hindi|fi:Finnish|vi:Vietnamese|he:Hebrew|uk:Ukrainian|el:Greek|ms:Malay|"
    "cs:Czech|ro:Romanian|da:Danish|hu:Hungarian|ta:Tamil|no:Norwegian|th:Thai|ur:Urdu|"
    "hr:Croatian|bg:Bulgarian|lt:Lithuanian|la:Latin|mi:Maori|ml:Malayalam|cy:Welsh|sk:Slovak|"
    "te:Telugu|fa:Persian (فارسی)|lv:Latvian|bn:Bengali|sr:Serbian|az:Azerbaijani|sl:Slovenian|"
    "kn:Kannada|et:Estonian|mk:Macedonian|br:Breton|eu:Basque|is:Icelandic|hy:Armenian|ne:Nepali|"
    "mn:Mongolian|bs:Bosnian|kk:Kazakh|sq:Albanian|sw:Swahili|gl:Galician|mr:Marathi|pa:Punjabi|"
    "si:Sinhala|km:Khmer|sn:Shona|yo:Yoruba|so:Somali|af:Afrikaans|oc:Occitan|ka:Georgian|"
    "be:Belarusian|tg:Tajik|sd:Sindhi|gu:Gujarati|am:Amharic|yi:Yiddish|lo:Lao|uz:Uzbek|fo:Faroese|"
    "ht:Haitian Creole|ps:Pashto|tk:Turkmen|nn:Nynorsk|mt:Maltese|sa:Sanskrit|lb:Luxembourgish|"
    "my:Myanmar|bo:Tibetan|tl:Tagalog|mg:Malagasy|as:Assamese|tt:Tatar|haw:Hawaiian|ln:Lingala|"
    "ha:Hausa|ba:Bashkir|jw:Javanese|su:Sundanese|yue:Cantonese"
).split("|"))
MODELS = ("large-v3", "large-v3-turbo", "medium", "small", "base", "tiny")


def language_choices():
    return ("auto — Automatic detection", "fa — " + LANGUAGES["fa"]) + tuple(
        f"{code} — {name}" for code, name in sorted(LANGUAGES.items(), key=lambda item:item[1])
        if code != "fa")


def validate_language(model, language):
    if language == "yue" and model in ("medium", "small", "base", "tiny"):
        raise ValueError("Cantonese requires large-v3 or large-v3-turbo.")
    if model.endswith(".en") and language not in ("en", "auto", None):
        raise ValueError("English-only model cannot transcribe this language.")

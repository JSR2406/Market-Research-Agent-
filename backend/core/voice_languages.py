"""Sarvam speech languages shared by the voice and advisor endpoints."""
from typing import Literal

VoiceLanguage = Literal["en-IN", "hi-IN", "mr-IN", "gu-IN", "bn-IN", "ta-IN", "te-IN", "kn-IN", "ml-IN", "pa-IN", "od-IN"]
LANGUAGE_NAMES = {
    "en-IN": "English", "hi-IN": "Hindi", "mr-IN": "Marathi",
    "gu-IN": "Gujarati", "bn-IN": "Bengali", "ta-IN": "Tamil",
    "te-IN": "Telugu", "kn-IN": "Kannada", "ml-IN": "Malayalam",
    "pa-IN": "Punjabi", "od-IN": "Odia",
}
SCRIPT_RANGES = {
    "hi-IN": (0x0900, 0x097F), "mr-IN": (0x0900, 0x097F),
    "bn-IN": (0x0980, 0x09FF), "pa-IN": (0x0A00, 0x0A7F),
    "gu-IN": (0x0A80, 0x0AFF), "od-IN": (0x0B00, 0x0B7F),
    "ta-IN": (0x0B80, 0x0BFF), "te-IN": (0x0C00, 0x0C7F),
    "kn-IN": (0x0C80, 0x0CFF), "ml-IN": (0x0D00, 0x0D7F),
}
REGIONAL_FALLBACK = {
    "mr-IN": "सध्या या भाषेत उत्तर उपलब्ध नाही. पुन्हा प्रयत्न करा किंवा इंग्रजी किंवा हिंदी निवडा.",
    "gu-IN": "હાલ આ ભાષામાં જવાબ ઉપલબ્ધ નથી. ફરી પ્રયાસ કરો અથવા અંગ્રેજી કે હિન્દી પસંદ કરો.",
    "bn-IN": "এই ভাষায় এখন উত্তর পাওয়া যাচ্ছে না। আবার চেষ্টা করুন অথবা ইংরেজি বা হিন্দি বেছে নিন।",
    "ta-IN": "இந்த மொழியில் தற்போது பதில் கிடைக்கவில்லை. மீண்டும் முயற்சிக்கவும் அல்லது ஆங்கிலம் அல்லது இந்தி தேர்ந்தெடுக்கவும்.",
    "te-IN": "ప్రస్తుతం ఈ భాషలో సమాధానం అందుబాటులో లేదు. మళ్లీ ప్రయత్నించండి లేదా ఇంగ్లీష్ లేదా హిందీని ఎంచుకోండి.",
    "kn-IN": "ಈ ಭಾಷೆಯಲ್ಲಿ ಈಗ ಉತ್ತರ ಲಭ್ಯವಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ ಅಥವಾ ಇಂಗ್ಲಿಷ್ ಅಥವಾ ಹಿಂದಿಯನ್ನು ಆಯ್ಕೆಮಾಡಿ.",
    "ml-IN": "ഈ ഭാഷയിൽ ഇപ്പോൾ മറുപടി ലഭ്യമല്ല. വീണ്ടും ശ്രമിക്കുക അല്ലെങ്കിൽ ഇംഗ്ലീഷോ ഹിന്ദിയോ തിരഞ്ഞെടുക്കുക.",
    "pa-IN": "ਇਸ ਭਾਸ਼ਾ ਵਿੱਚ ਇਸ ਵੇਲੇ ਜਵਾਬ ਉਪਲਬਧ ਨਹੀਂ ਹੈ। ਮੁੜ ਕੋਸ਼ਿਸ਼ ਕਰੋ ਜਾਂ ਅੰਗਰੇਜ਼ੀ ਜਾਂ ਹਿੰਦੀ ਚੁਣੋ।",
    "od-IN": "ଏହି ଭାଷାରେ ବର୍ତ୍ତମାନ ଉତ୍ତର ଉପଲବ୍ଧ ନାହିଁ। ପୁନଃ ଚେଷ୍ଟା କରନ୍ତୁ କିମ୍ବା ଇଂରାଜୀ ବା ହିନ୍ଦୀ ବାଛନ୍ତୁ।",
}


def contains_language_script(text: str, language: str) -> bool:
    bounds = SCRIPT_RANGES.get(language)
    return bounds is None or any(bounds[0] <= ord(char) <= bounds[1] for char in text)


def infer_language(text: str) -> str:
    # Hindi is the default for ambiguous Devanagari; Marathi uses explicit selection.
    return next((code for code in SCRIPT_RANGES if contains_language_script(text, code)), "en-IN")

UI_LANGUAGE_NAMES = {("or" if code == "od-IN" else code[:2]): name for code, name in LANGUAGE_NAMES.items()}

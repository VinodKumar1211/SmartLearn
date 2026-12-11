"""Tiny UI translation table (navigation labels). Add more languages / keys as needed."""
T = {
    "en": {},
    "hi": {"Dashboard": "डैशबोर्ड", "My Classes": "मेरी कक्षाएँ", "Learning Path": "सीखने का मार्ग", "Study Materials": "अध्ययन सामग्री",
           "AI Tutor": "एआई ट्यूटर", "Assignments": "असाइनमेंट", "Tests & Quizzes": "परीक्षाएँ और क्विज़", "Progress": "प्रगति",
           "Forum": "चर्चा मंच", "Live Classes": "लाइव कक्षाएँ", "Certificates": "प्रमाणपत्र", "Rewards": "पुरस्कार",
           "Resources": "संसाधन", "Files": "फ़ाइलें", "Settings": "सेटिंग्स", "Courses": "पाठ्यक्रम", "Logout": "लॉग आउट", "Login": "लॉग इन"},
    "kn": {"Dashboard": "ಡ್ಯಾಶ್‌ಬೋರ್ಡ್", "My Classes": "ನನ್ನ ತರಗತಿಗಳು", "Learning Path": "ಕಲಿಕೆಯ ಮಾರ್ಗ", "Study Materials": "ಅಧ್ಯಯನ ಸಾಮಗ್ರಿ",
           "AI Tutor": "ಎಐ ಬೋಧಕ", "Assignments": "ನಿಯೋಜನೆಗಳು", "Tests & Quizzes": "ಪರೀಕ್ಷೆಗಳು ಮತ್ತು ರಸಪ್ರಶ್ನೆಗಳು", "Progress": "ಪ್ರಗತಿ",
           "Forum": "ಚರ್ಚಾ ವೇದಿಕೆ", "Live Classes": "ಲೈವ್ ತರಗತಿಗಳು", "Certificates": "ಪ್ರಮಾಣಪತ್ರಗಳು", "Rewards": "ಬಹುಮಾನಗಳು",
           "Resources": "ಸಂಪನ್ಮೂಲಗಳು", "Files": "ಕಡತಗಳು", "Settings": "ಸೆಟ್ಟಿಂಗ್‌ಗಳು", "Courses": "ಕೋರ್ಸ್‌ಗಳು", "Logout": "ಲಾಗ್ ಔಟ್", "Login": "ಲಾಗಿನ್"},
}
LANGS = {"en": "English", "hi": "हिन्दी (Hindi)", "kn": "ಕನ್ನಡ (Kannada)"}
SPEECH = {"en": "en-IN", "hi": "hi-IN", "kn": "kn-IN"}


def translate(lang, text):
    return T.get(lang or "en", {}).get(text, text)

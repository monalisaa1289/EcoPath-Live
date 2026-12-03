"""Assistant phrases in each supported language.

To add a language: add an entry to LANGUAGES, DIRECTIONS and MESSAGES,
plus its keywords in assistant.py. Have a native speaker review the text.
"""

# code -> (display name, speech-recognition locale)
LANGUAGES = {
    "en": ("English", "en-IN"),
    "hi": ("हिन्दी (Hindi)", "hi-IN"),
    "mr": ("मराठी (Marathi)", "mr-IN"),
    "ta": ("தமிழ் (Tamil)", "ta-IN"),
    "te": ("తెలుగు (Telugu)", "te-IN"),
    "bn": ("বাংলা (Bengali)", "bn-IN"),
    "kn": ("ಕನ್ನಡ (Kannada)", "kn-IN"),
}

# Order must match geo.COMPASS: N, NE, E, SE, S, SW, W, NW
DIRECTIONS = {
    "en": ["north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"],
    "hi": ["उत्तर", "उत्तर-पूर्व", "पूर्व", "दक्षिण-पूर्व", "दक्षिण", "दक्षिण-पश्चिम", "पश्चिम", "उत्तर-पश्चिम"],
    "mr": ["उत्तर", "ईशान्य", "पूर्व", "आग्नेय", "दक्षिण", "नैऋत्य", "पश्चिम", "वायव्य"],
    "ta": ["வடக்கு", "வடகிழக்கு", "கிழக்கு", "தென்கிழக்கு", "தெற்கு", "தென்மேற்கு", "மேற்கு", "வடமேற்கு"],
    "te": ["ఉత్తరం", "ఈశాన్యం", "తూర్పు", "ఆగ్నేయం", "దక్షిణం", "నైరుతి", "పడమర", "వాయువ్యం"],
    "bn": ["উত্তর", "উত্তর-পূর্ব", "পূর্ব", "দক্ষিণ-পূর্ব", "দক্ষিণ", "দক্ষিণ-পশ্চিম", "পশ্চিম", "উত্তর-পশ্চিম"],
    "kn": ["ಉತ್ತರ", "ಈಶಾನ್ಯ", "ಪೂರ್ವ", "ಆಗ್ನೇಯ", "ದಕ್ಷಿಣ", "ನೈಋತ್ಯ", "ಪಶ್ಚಿಮ", "ವಾಯವ್ಯ"],
}

MESSAGES = {
    "en": {
        "guide": "Your chosen spot: {name}. Walk {dir} for about {dist} metres, around {mins} minutes.",
        "recommend": "Best cool spot: {name}. Walk {dir} for about {dist} metres, around {mins} minutes.",
        "inside": "You are already in {name}. Stay under the trees and enjoy the shade.",
        "weather": "Right now it feels like {feels}°C, with wind at {wind} km/h.",
        "no_spots": "I could not find shaded spots within {radius} metres. Try a larger search radius or another place.",
        "moved": "Location set to {place}.",
        "not_found": "I could not find {place}. Try a more specific name.",
        "wrong_way": "No problem. From where you are now, walk {dir} for about {dist} metres to reach {name}.",
        "arrived": "You have arrived at {name}. Enjoy the shade!",
        "need_location": "Please share your live location or search for a place first.",
        "no_target": "Pick a spot first, then I can re-route you.",
    },
    "hi": {
        "guide": "आपकी चुनी हुई जगह: {name}। {dir} दिशा में लगभग {dist} मीटर चलें, करीब {mins} मिनट।",
        "recommend": "सबसे ठंडी छायादार जगह: {name}। {dir} दिशा में लगभग {dist} मीटर चलें, करीब {mins} मिनट।",
        "inside": "आप पहले से ही {name} में हैं। पेड़ों के नीचे रहें और छाया का आनंद लें।",
        "weather": "अभी महसूस होने वाला तापमान {feels}°C है, हवा {wind} किमी/घंटा।",
        "no_spots": "{radius} मीटर के भीतर कोई छायादार जगह नहीं मिली। दायरा बढ़ाएँ या कोई और जगह खोजें।",
        "moved": "स्थान {place} पर सेट किया गया।",
        "not_found": "{place} नहीं मिला। कृपया और सटीक नाम बताएँ।",
        "wrong_way": "कोई बात नहीं। अभी आप जहाँ हैं, वहाँ से {dir} दिशा में लगभग {dist} मीटर चलकर {name} पहुँचें।",
        "arrived": "आप {name} पहुँच गए हैं। छाया का आनंद लें!",
        "need_location": "कृपया पहले अपना लाइव स्थान साझा करें या कोई जगह खोजें।",
        "no_target": "पहले कोई जगह चुनें, फिर मैं नया रास्ता बता सकता हूँ।",
    },
    "mr": {
        "guide": "तुम्ही निवडलेली जागा: {name}. {dir} दिशेने सुमारे {dist} मीटर चाला, साधारण {mins} मिनिटे.",
        "recommend": "सर्वात थंड सावलीची जागा: {name}. {dir} दिशेने सुमारे {dist} मीटर चाला, साधारण {mins} मिनिटे.",
        "inside": "तुम्ही आधीच {name} मध्ये आहात. झाडांखाली थांबा आणि सावलीचा आनंद घ्या.",
        "weather": "सध्या जाणवणारे तापमान {feels}°C आहे, वारा {wind} किमी/तास.",
        "no_spots": "{radius} मीटरच्या आत सावलीची जागा सापडली नाही. अंतर वाढवा किंवा दुसरी जागा शोधा.",
        "moved": "ठिकाण {place} वर सेट केले.",
        "not_found": "{place} सापडले नाही. कृपया अधिक नेमके नाव सांगा.",
        "wrong_way": "काही हरकत नाही. तुम्ही आता जिथे आहात तिथून {dir} दिशेने सुमारे {dist} मीटर चालून {name} येथे पोहोचा.",
        "arrived": "तुम्ही {name} येथे पोहोचलात. सावलीचा आनंद घ्या!",
        "need_location": "कृपया आधी तुमचे लाइव्ह ठिकाण शेअर करा किंवा एखादी जागा शोधा.",
        "no_target": "आधी एखादी जागा निवडा, मग मी नवीन मार्ग सांगेन.",
    },
    "ta": {
        "guide": "நீங்கள் தேர்ந்தெடுத்த இடம்: {name}. {dir} திசையில் சுமார் {dist} மீட்டர் நடக்கவும், சுமார் {mins} நிமிடங்கள்.",
        "recommend": "சிறந்த குளிர்ச்சியான நிழல் இடம்: {name}. {dir} திசையில் சுமார் {dist} மீட்டர் நடக்கவும், சுமார் {mins} நிமிடங்கள்.",
        "inside": "நீங்கள் ஏற்கனவே {name} இல் இருக்கிறீர்கள். மரங்களின் கீழ் இருந்து நிழலை அனுபவியுங்கள்.",
        "weather": "இப்போது உணரப்படும் வெப்பநிலை {feels}°C, காற்று {wind} கி.மீ/மணி.",
        "no_spots": "{radius} மீட்டருக்குள் நிழலான இடம் எதுவும் கிடைக்கவில்லை. தூரத்தை அதிகரிக்கவும் அல்லது வேறு இடத்தைத் தேடவும்.",
        "moved": "இடம் {place} என அமைக்கப்பட்டது.",
        "not_found": "{place} கிடைக்கவில்லை. இன்னும் துல்லியமான பெயரைக் கூறவும்.",
        "wrong_way": "பரவாயில்லை. நீங்கள் இப்போது இருக்கும் இடத்திலிருந்து {dir} திசையில் சுமார் {dist} மீட்டர் நடந்து {name} அடையுங்கள்.",
        "arrived": "நீங்கள் {name} அடைந்துவிட்டீர்கள். நிழலை அனுபவியுங்கள்!",
        "need_location": "முதலில் உங்கள் நேரடி இருப்பிடத்தைப் பகிரவும் அல்லது ஒரு இடத்தைத் தேடவும்.",
        "no_target": "முதலில் ஒரு இடத்தைத் தேர்ந்தெடுக்கவும், பிறகு புதிய வழியைச் சொல்கிறேன்.",
    },
    "te": {
        "guide": "మీరు ఎంచుకున్న ప్రదేశం: {name}. {dir} దిశగా సుమారు {dist} మీటర్లు నడవండి, దాదాపు {mins} నిమిషాలు.",
        "recommend": "ఉత్తమ చల్లని నీడ ప్రదేశం: {name}. {dir} దిశగా సుమారు {dist} మీటర్లు నడవండి, దాదాపు {mins} నిమిషాలు.",
        "inside": "మీరు ఇప్పటికే {name}లో ఉన్నారు. చెట్ల కింద ఉండి నీడను ఆస్వాదించండి.",
        "weather": "ప్రస్తుతం అనిపించే ఉష్ణోగ్రత {feels}°C, గాలి {wind} కి.మీ/గం.",
        "no_spots": "{radius} మీటర్ల లోపల నీడ ఉన్న ప్రదేశం దొరకలేదు. దూరాన్ని పెంచండి లేదా వేరే ప్రదేశం వెతకండి.",
        "moved": "ప్రదేశం {place}గా సెట్ చేయబడింది.",
        "not_found": "{place} దొరకలేదు. దయచేసి మరింత స్పష్టమైన పేరు చెప్పండి.",
        "wrong_way": "పరవాలేదు. మీరు ఇప్పుడు ఉన్న చోటు నుండి {dir} దిశగా సుమారు {dist} మీటర్లు నడిచి {name} చేరుకోండి.",
        "arrived": "మీరు {name} చేరుకున్నారు. నీడను ఆస్వాదించండి!",
        "need_location": "దయచేసి ముందుగా మీ లైవ్ ప్రదేశాన్ని షేర్ చేయండి లేదా ఒక ప్రదేశాన్ని వెతకండి.",
        "no_target": "ముందుగా ఒక ప్రదేశాన్ని ఎంచుకోండి, తర్వాత కొత్త మార్గం చెబుతాను.",
    },
    "bn": {
        "guide": "আপনার বেছে নেওয়া জায়গা: {name}। {dir} দিকে প্রায় {dist} মিটার হাঁটুন, প্রায় {mins} মিনিট।",
        "recommend": "সবচেয়ে ঠান্ডা ছায়াময় জায়গা: {name}। {dir} দিকে প্রায় {dist} মিটার হাঁটুন, প্রায় {mins} মিনিট।",
        "inside": "আপনি ইতিমধ্যে {name}-এ আছেন। গাছের নিচে থাকুন এবং ছায়া উপভোগ করুন।",
        "weather": "এখন অনুভূত তাপমাত্রা {feels}°C, বাতাস {wind} কিমি/ঘণ্টা।",
        "no_spots": "{radius} মিটারের মধ্যে কোনো ছায়াময় জায়গা পাওয়া যায়নি। দূরত্ব বাড়ান বা অন্য জায়গা খুঁজুন।",
        "moved": "অবস্থান {place} হিসেবে সেট করা হয়েছে।",
        "not_found": "{place} খুঁজে পাওয়া যায়নি। আরও নির্দিষ্ট নাম বলুন।",
        "wrong_way": "কোনো সমস্যা নেই। আপনি এখন যেখানে আছেন সেখান থেকে {dir} দিকে প্রায় {dist} মিটার হেঁটে {name} পৌঁছান।",
        "arrived": "আপনি {name} পৌঁছে গেছেন। ছায়া উপভোগ করুন!",
        "need_location": "অনুগ্রহ করে আগে আপনার লাইভ অবস্থান শেয়ার করুন বা একটি জায়গা খুঁজুন।",
        "no_target": "আগে একটি জায়গা বেছে নিন, তারপর আমি নতুন পথ বলব।",
    },
    "kn": {
        "guide": "ನೀವು ಆಯ್ಕೆ ಮಾಡಿದ ಸ್ಥಳ: {name}. {dir} ದಿಕ್ಕಿನಲ್ಲಿ ಸುಮಾರು {dist} ಮೀಟರ್ ನಡೆಯಿರಿ, ಸುಮಾರು {mins} ನಿಮಿಷಗಳು.",
        "recommend": "ಅತ್ಯುತ್ತಮ ತಂಪಾದ ನೆರಳಿನ ಸ್ಥಳ: {name}. {dir} ದಿಕ್ಕಿನಲ್ಲಿ ಸುಮಾರು {dist} ಮೀಟರ್ ನಡೆಯಿರಿ, ಸುಮಾರು {mins} ನಿಮಿಷಗಳು.",
        "inside": "ನೀವು ಈಗಾಗಲೇ {name} ನಲ್ಲಿ ಇದ್ದೀರಿ. ಮರಗಳ ಕೆಳಗೆ ಇದ್ದು ನೆರಳನ್ನು ಆನಂದಿಸಿ.",
        "weather": "ಈಗ ಅನುಭವವಾಗುವ ತಾಪಮಾನ {feels}°C, ಗಾಳಿ {wind} ಕಿ.ಮೀ/ಗಂ.",
        "no_spots": "{radius} ಮೀಟರ್ ಒಳಗೆ ನೆರಳಿನ ಸ್ಥಳ ಸಿಗಲಿಲ್ಲ. ದೂರವನ್ನು ಹೆಚ್ಚಿಸಿ ಅಥವಾ ಬೇರೆ ಸ್ಥಳವನ್ನು ಹುಡುಕಿ.",
        "moved": "ಸ್ಥಳವನ್ನು {place} ಎಂದು ಹೊಂದಿಸಲಾಗಿದೆ.",
        "not_found": "{place} ಸಿಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಹೆಚ್ಚು ನಿಖರವಾದ ಹೆಸರನ್ನು ಹೇಳಿ.",
        "wrong_way": "ಪರವಾಗಿಲ್ಲ. ನೀವು ಈಗ ಇರುವ ಸ್ಥಳದಿಂದ {dir} ದಿಕ್ಕಿನಲ್ಲಿ ಸುಮಾರು {dist} ಮೀಟರ್ ನಡೆದು {name} ತಲುಪಿ.",
        "arrived": "ನೀವು {name} ತಲುಪಿದ್ದೀರಿ. ನೆರಳನ್ನು ಆನಂದಿಸಿ!",
        "need_location": "ದಯವಿಟ್ಟು ಮೊದಲು ನಿಮ್ಮ ಲೈವ್ ಸ್ಥಳವನ್ನು ಹಂಚಿಕೊಳ್ಳಿ ಅಥವಾ ಒಂದು ಸ್ಥಳವನ್ನು ಹುಡುಕಿ.",
        "no_target": "ಮೊದಲು ಒಂದು ಸ್ಥಳವನ್ನು ಆಯ್ಕೆ ಮಾಡಿ, ನಂತರ ಹೊಸ ಮಾರ್ಗವನ್ನು ಹೇಳುತ್ತೇನೆ.",
    },
}


def t(lang: str, key: str, **kwargs) -> str:
    table = MESSAGES.get(lang, MESSAGES["en"])
    return table.get(key, MESSAGES["en"][key]).format(**kwargs)


def direction_word(lang: str, idx: int) -> str:
    return DIRECTIONS.get(lang, DIRECTIONS["en"])[idx % 8]

export type LangCode = "en" | "kn" | "hi" | "ta" | "te" | "ml" | "mr" | "bn" | "gu" | "pa";

export interface LanguageOption {
  code: LangCode;
  name: string;
  nativeName: string;
  speechLocale: string;
}

export const SUPPORTED_LANGUAGES: LanguageOption[] = [
  { code: "en", name: "English", nativeName: "English", speechLocale: "en-IN" },
  { code: "kn", name: "Kannada", nativeName: "ಕನ್ನಡ", speechLocale: "kn-IN" },
  { code: "hi", name: "Hindi", nativeName: "हिन्दी", speechLocale: "hi-IN" },
  { code: "ta", name: "Tamil", nativeName: "தமிழ்", speechLocale: "ta-IN" },
  { code: "te", name: "Telugu", nativeName: "తెలుగు", speechLocale: "te-IN" },
  { code: "ml", name: "Malayalam", nativeName: "മലയാളം", speechLocale: "ml-IN" },
  { code: "mr", name: "Marathi", nativeName: "मराठी", speechLocale: "mr-IN" },
  { code: "bn", name: "Bengali", nativeName: "বাংলা", speechLocale: "bn-IN" },
  { code: "gu", name: "Gujarati", nativeName: "ગુજરાતી", speechLocale: "gu-IN" },
  { code: "pa", name: "Punjabi", nativeName: "ਪੰਜਾਬੀ", speechLocale: "pa-IN" },
];

type TranslationKeys = {
  tagline: string;
  heroTitle: string;
  heroSubtitle: string;
  scanWasteCta: string;
  scheduleCollectionCta: string;
  navHome: string;
  navScanner: string;
  navSegregation: string;
  navCollection: string;
  navMap: string;
  navMarketplace: string;
  navCommunity: string;
  navEducation: string;
  navActivity: string;
  navProfile: string;
  aiAssistantTitle: string;
  askPlaceholder: string;
};

const EN: TranslationKeys = {
  tagline: "Turn Waste Into Worth.",
  heroTitle: "Make Every Waste Decision Smarter.",
  heroSubtitle: "Identify, segregate, recycle and manage waste with the power of AI.",
  scanWasteCta: "Scan Your Waste",
  scheduleCollectionCta: "Schedule Collection",
  navHome: "Home",
  navScanner: "AI Waste Scanner",
  navSegregation: "Segregation Guide",
  navCollection: "Collection Services",
  navMap: "Recycling Map",
  navMarketplace: "Recycle Marketplace",
  navCommunity: "Community",
  navEducation: "Education",
  navActivity: "My Activity",
  navProfile: "Profile",
  aiAssistantTitle: "WasteWise AI",
  askPlaceholder: "Ask about segregation, recycling, or disposal...",
};

export const TRANSLATIONS: Record<LangCode, Partial<TranslationKeys>> = {
  en: EN,
  kn: {
    tagline: "ತ್ಯಾಜ್ಯವನ್ನು ಮೌಲ್ಯವನ್ನಾಗಿ ಪರಿವರ್ತಿಸಿ.",
    heroTitle: "ಪ್ರತಿ ತ್ಯಾಜ್ಯ ನಿರ್ಧಾರವನ್ನು ಚುರುಕಾಗಿ ಮಾಡಿ.",
    heroSubtitle: "AI ಶಕ್ತಿಯೊಂದಿಗೆ ತ್ಯಾಜ್ಯವನ್ನು ಗುರುತಿಸಿ, ವಿಂಗಡಿಸಿ, ಮರುಬಳಕೆ ಮಾಡಿ ಮತ್ತು ನಿರ್ವಹಿಸಿ.",
    scanWasteCta: "ತ್ಯಾಜ್ಯ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ",
    scheduleCollectionCta: "ಸಂಗ್ರಹಣೆ ನಿಗದಿಪಡಿಸಿ",
    navHome: "ಮುಖಪುಟ",
    navScanner: "AI ಸ್ಕ್ಯಾನರ್",
    navSegregation: "ವಿಂಗಡಣೆ ಮಾರ್ಗದರ್ಶಿ",
    navCollection: "ಸಂಗ್ರಹ ಸೇವೆಗಳು",
    navMap: "ಮರುಬಳಕೆ ನಕ್ಷೆ",
    navMarketplace: "ಮರುಬಳಕೆ ಮಾರುಕಟ್ಟೆ",
    navCommunity: "ಸಮುದಾಯ",
    navEducation: "ಶಿಕ್ಷಣ",
    navActivity: "ನನ್ನ ಚಟುವಟಿಕೆ",
    navProfile: "ಪ್ರೊಫೈಲ್",
  },
  hi: {
    tagline: "कचरे को मूल्य में बदलें।",
    heroTitle: "हर कचरा निर्णय को अधिक स्मार्ट बनाएं।",
    heroSubtitle: "AI की शक्ति से कचरे की पहचान करें, अलग करें, रीसायकल करें और प्रबंधन करें।",
    scanWasteCta: "कचरा स्कैन करें",
    scheduleCollectionCta: "पिकअप शेड्यूल करें",
    navHome: "होम",
    navScanner: "AI वेस्ट स्कैनर",
    navSegregation: "पृथक्करण गाइड",
    navCollection: "कलेक्शन सेवाएं",
    navMap: "रीसाइक्लिंग मैप",
    navMarketplace: "रीसायकल मार्केटप्लेस",
    navCommunity: "समुदाय",
    navEducation: "पर्यावरण शिक्षा",
    navActivity: "मेरी गतिविधि",
    navProfile: "प्रोफ़ाइल",
  },
  ta: {
    tagline: "கழிவை மதிப்பாக மாற்றுங்கள்.",
    heroTitle: "ஒவ்வொரு கழிவு முடிவையும் புத்திசாலித்தனமாக்குங்கள்.",
    heroSubtitle: "AI உதவியுடன் கழிவுகளை அடையாளம் காணுங்கள், பிரிக்கவும், மறுசுழற்சி செய்யவும்.",
    scanWasteCta: "கழிவை ஸ்கேன் செய்",
    scheduleCollectionCta: "சேகரிப்பை திட்டமிடு",
    navHome: "முகப்பு",
    navScanner: "AI ஸ்கேனர்",
    navSegregation: "பிரிப்பு வழிகாட்டி",
    navCollection: "சேகரிப்பு சேவை",
    navMap: "மறுசுழற்சி வரைபடம்",
    navMarketplace: "மறுசுழற்சி சந்தை",
    navCommunity: "சமூகம்",
    navEducation: "கல்வி",
    navActivity: "என் செயல்பாடு",
    navProfile: "சுயவிவரம்",
  },
  te: {
    tagline: "వ్యర్థాలను విలువగా మార్చండి.",
    heroTitle: "ప్రతి వ్యర్థాల నిర్ణయాన్ని మరింత తెలివిగా చేయండి.",
    heroSubtitle: "AI శక్తితో వ్యర్థాలను గుర్తించండి, వేరు చేయండి, రీసైకిల్ చేయండి.",
    scanWasteCta: "వ్యర్థాలను స్కాన్ చేయండి",
    scheduleCollectionCta: "సేకరణ షెడ్యూల్ చేయండి",
    navHome: "హోమ్",
    navScanner: "AI స్కానర్",
    navSegregation: "విభజన గైడ్",
    navCollection: "సేకరణ సేవలు",
    navMap: "రీసైక్లింగ్ మ్యాప్",
    navMarketplace: "మార్కెట్‌ప్లేస్",
    navCommunity: "కమ్యూనిటీ",
    navEducation: "విద్య",
    navActivity: "నా కార్యాచరణ",
    navProfile: "ప్రొఫైల్",
  },
  ml: {
    tagline: "മാലിന്യത്തെ മൂല്യമാക്കി മാറ്റൂ.",
    heroTitle: "ഓരോ മാലിന്യ തീരുമാനവും കൂടുതൽ സ്മാർട്ടാക്കൂ.",
    heroSubtitle: "AI-യുടെ സഹായത്തോടെ മാലിന്യം തിരിച്ചറിയുക, വേർതിരിക്കുക, റീസൈക്കിൾ ചെയ്യുക.",
    scanWasteCta: "മാലിന്യം സ്കാൻ ചെയ്യുക",
    scheduleCollectionCta: "ശേഖരണം ഷെഡ്യൂൾ ചെയ്യുക",
    navHome: "ഹോം",
    navScanner: "AI സ്കാനർ",
    navSegregation: "വേർതിരിക്കൽ ഗൈഡ്",
    navCollection: "ശേഖരണ സേവനം",
    navMap: "റീസൈക്ലിംഗ് മാപ്പ്",
    navMarketplace: "മാർക്കറ്റ്പ്ലേസ്",
    navCommunity: "കമ്മ്യൂണിറ്റി",
    navEducation: "വിദ്യാഭ്യാസം",
    navActivity: "എന്റെ പ്രവർത്തനം",
    navProfile: "പ്രൊഫൈൽ",
  },
  mr: {
    tagline: "कचऱ्याचे मूल्यात रूपांतर करा.",
    heroTitle: "कचऱ्याबाबतचा प्रत्येक निर्णय अधिक स्मार्ट बनवा.",
    heroSubtitle: "AI च्या मदतीने कचरा ओळखा, वेगळा करा, पुनर्वापर करा आणि व्यवस्थापित करा.",
    scanWasteCta: "कचरा स्कॅन करा",
    scheduleCollectionCta: "संकलन शेड्यूल करा",
    navHome: "मुख्यपृष्ठ",
    navScanner: "AI स्कॅनर",
    navSegregation: "वर्गीकरण मार्गदर्शक",
    navCollection: "संकलन सेवा",
    navMap: "पुनर्वापर नकाशा",
    navMarketplace: "मार्केटप्लेस",
    navCommunity: "समुदाय",
    navEducation: "शिक्षण",
    navActivity: "माझी क्रिया",
    navProfile: "प्रोफाइल",
  },
  bn: {
    tagline: "বর্জ্যকে সম্পদে পরিণত করুন।",
    heroTitle: "প্রতিটি বর্জ্য সিদ্ধান্তকে আরও স্মার্ট করুন।",
    heroSubtitle: "AI-এর সাহায্যে বর্জ্য শনাক্ত করুন, আলাদা করুন এবং রিসাইকেল করুন।",
    scanWasteCta: "বর্জ্য স্ক্যান করুন",
    scheduleCollectionCta: "সংগ্রহের সময় ঠিক করুন",
    navHome: "হোম",
    navScanner: "AI স্ক্যানার",
    navSegregation: "পৃথকীকরণ গাইড",
    navCollection: "সংগ্রহ সেবা",
    navMap: "রিসাইক্লিং ম্যাপ",
    navMarketplace: "মার্কেটপ্লেস",
    navCommunity: "কমিউনিটি",
    navEducation: "শিক্ষা",
    navActivity: "আমার কার্যক্রম",
    navProfile: "প্রোফাইল",
  },
  gu: {
    tagline: "કચરાને મૂલ્યમાં બદલો.",
    heroTitle: "દરેક કચરાનો નિર્ણય વધુ સ્માર્ટ બનાવો.",
    heroSubtitle: "AI ની મદદથી કચરો ઓળખો, અલગ કરો અને રિસાયકલ કરો.",
    scanWasteCta: "કચરો સ્કેન કરો",
    scheduleCollectionCta: "કલેક્શન શેડ્યૂલ કરો",
    navHome: "હોમ",
    navScanner: "AI સ્કેનર",
    navSegregation: "વર્ગીકરણ માર્ગદર્શિકા",
    navCollection: "કલેક્શન સેવાઓ",
    navMap: "રિસાયક્લિંગ મેપ",
    navMarketplace: "માર્કેટપ્લેસ",
    navCommunity: "સમુદાય",
    navEducation: "શિક્ષણ",
    navActivity: "મારી પ્રવૃત્તિ",
    navProfile: "પ્રોફાઇલ",
  },
  pa: {
    tagline: "ਕੂੜੇ ਨੂੰ ਕੀਮਤ ਵਿੱਚ ਬਦਲੋ।",
    heroTitle: "ਹਰ ਕੂੜੇ ਦੇ ਫੈਸਲੇ ਨੂੰ ਸਮਾਰਟ ਬਣਾਓ।",
    heroSubtitle: "AI ਦੀ ਮਦਦ ਨਾਲ ਕੂੜੇ ਦੀ ਪਛਾਣ ਕਰੋ, ਵੱਖ ਕਰੋ ਅਤੇ ਰੀਸਾਈਕਲ ਕਰੋ।",
    scanWasteCta: "ਕੂੜਾ ਸਕੈਨ ਕਰੋ",
    scheduleCollectionCta: "ਕੁਲੇਕਸ਼ਨ ਸ਼ਡਿਊਲ ਕਰੋ",
    navHome: "ਹੋਮ",
    navScanner: "AI ਸਕੈਨਰ",
    navSegregation: "ਵੱਖ ਕਰਨ ਦੀ ਗਾਈਡ",
    navCollection: "ਕੁਲੇਕਸ਼ਨ ਸੇਵਾਵਾਂ",
    navMap: "ਰੀਸਾਈਕਲਿੰਗ ਨਕਸ਼ਾ",
    navMarketplace: "ਮਾਰਕੀਟਪਲੇਸ",
    navCommunity: "ਭਾਈਚਾਰਾ",
    navEducation: "ਸਿੱਖਿਆ",
    navActivity: "ਮੇਰੀ ਗਤੀਵਿਧੀ",
    navProfile: "ਪ੍ਰੋਫਾਈਲ",
  },
};

export function t(lang: LangCode, key: keyof TranslationKeys): string {
  return TRANSLATIONS[lang]?.[key] || EN[key];
}

import React, { createContext, useContext, useState } from "react";
import { LangCode, SUPPORTED_LANGUAGES, t } from "../i18n/translations";

interface LanguageContextValue {
  lang: LangCode;
  setLang: (code: LangCode) => void;
  tr: (key: Parameters<typeof t>[1]) => string;
  speechLocale: string;
}

const LanguageContext = createContext<LanguageContextValue | undefined>(undefined);

export function LanguageProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<LangCode>(() => {
    const saved = localStorage.getItem("ww_lang") as LangCode | null;
    return saved && SUPPORTED_LANGUAGES.some((l) => l.code === saved) ? saved : "en";
  });

  const setLang = (code: LangCode) => {
    localStorage.setItem("ww_lang", code);
    setLangState(code);
  };

  const speechLocale = SUPPORTED_LANGUAGES.find((l) => l.code === lang)?.speechLocale || "en-IN";

  return (
    <LanguageContext.Provider value={{ lang, setLang, tr: (k) => t(lang, k), speechLocale }}>
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage() {
  const ctx = useContext(LanguageContext);
  if (!ctx) throw new Error("useLanguage must be used within LanguageProvider");
  return ctx;
}

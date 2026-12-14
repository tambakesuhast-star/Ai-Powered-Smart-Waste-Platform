import React, { useState } from "react";
import { Download, LogOut, ShieldAlert, Trash2, UserCheck } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { LangCode, SUPPORTED_LANGUAGES } from "../i18n/translations";
import { apiFetch } from "../lib/api";

const DEMO_ACCOUNTS = [
  { email: "citizen@wastewise.in", label: "Citizen (Aarav)" },
  { email: "collector@wastewise.in", label: "Collector (Ramesh)" },
  { email: "recycler@wastewise.in", label: "Recycler (GreenCycle)" },
  { email: "business@wastewise.in", label: "Business (EcoHeights)" },
  { email: "municipal@wastewise.in", label: "Municipal Officer" },
  { email: "admin@wastewise.in", label: "Platform Admin" },
];

export default function ProfilePage() {
  const { user, login, register, logout, refreshUser } = useAuth();
  const { lang, setLang } = useLanguage();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState("citizen");
  const [city, setCity] = useState("Bengaluru");
  const [pinCode, setPinCode] = useState("560001");
  const [consent, setConsent] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const handleAuth = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      if (mode === "login") {
        await login(email, password);
      } else {
        await register({
          email,
          password,
          full_name: fullName,
          role,
          city,
          pin_code: pinCode,
          preferred_language: lang,
          dpdp_consent_given: consent,
        });
      }
    } catch (err: any) {
      setError(err.message);
    }
  };

  const quickDemoLogin = async (demoEmail: string) => {
    setError(null);
    try {
      await login(demoEmail, "WasteWise@2026");
    } catch (err: any) {
      setError(err.message);
    }
  };

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/users/profile", {
      method: "PUT",
      body: JSON.stringify({ city, pin_code: pinCode }),
    });
    await apiFetch("/users/preferences", {
      method: "PUT",
      body: JSON.stringify({ preferred_language: lang }),
    });
    await refreshUser();
    setNotice("Profile & language preferences saved.");
  };

  const exportDpdpData = async () => {
    const data = await apiFetch("/auth/export-data");
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "wastewise-dpdp-export.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  const deleteAccount = async () => {
    if (!window.confirm("Are you sure? Under DPDP Act 2023, this permanently anonymizes and deletes your account.")) return;
    await apiFetch("/auth/account", { method: "DELETE" });
    logout();
  };

  if (!user) {
    return (
      <div className="max-w-xl mx-auto space-y-6">
        <div className="bg-white rounded-3xl p-6 sm:p-8 border border-emerald-100 shadow-sm space-y-5">
          <div className="flex gap-2 bg-[#F9FBF9] p-1 rounded-2xl border border-emerald-100">
            <button
              onClick={() => setMode("login")}
              className={`flex-1 py-2 rounded-xl text-sm font-bold ${mode === "login" ? "bg-[#1B4332] text-white" : "text-gray-600"}`}
            >
              Sign In
            </button>
            <button
              onClick={() => setMode("register")}
              className={`flex-1 py-2 rounded-xl text-sm font-bold ${mode === "register" ? "bg-[#1B4332] text-white" : "text-gray-600"}`}
            >
              Create Account
            </button>
          </div>

          <form onSubmit={handleAuth} className="space-y-3.5">
            {mode === "register" && (
              <>
                <input value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Full Name" required className="w-full border border-emerald-200 rounded-xl px-3.5 py-2.5 text-sm" />
                <div className="grid grid-cols-2 gap-3">
                  <select value={role} onChange={(e) => setRole(e.target.value)} className="border border-emerald-200 rounded-xl px-3 py-2.5 text-sm bg-white">
                    <option value="citizen">Citizen / Household</option>
                    <option value="recycler">Recycler / Scrap Dealer</option>
                    <option value="business">Business / Apartment / School</option>
                  </select>
                  <input value={city} onChange={(e) => setCity(e.target.value)} placeholder="City" className="border border-emerald-200 rounded-xl px-3.5 py-2.5 text-sm" />
                </div>
              </>
            )}
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email address" required className="w-full border border-emerald-200 rounded-xl px-3.5 py-2.5 text-sm" />
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Password (min 8 chars)" required className="w-full border border-emerald-200 rounded-xl px-3.5 py-2.5 text-sm" />

            {mode === "register" && (
              <label className="flex items-start gap-2 text-xs text-gray-700">
                <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-0.5" />
                <span>I consent to WasteWise processing my account data in compliance with the DPDP Act, 2023.</span>
              </label>
            )}

            {error && <div className="text-xs bg-red-50 border border-red-200 text-red-700 p-3 rounded-xl">{error}</div>}
            <button type="submit" className="w-full bg-[#1B4332] hover:bg-[#2D6A4F] text-white font-bold py-3 rounded-2xl">
              {mode === "login" ? "Sign In" : "Register"}
            </button>
          </form>
        </div>

        {/* Demo Role Switcher */}
        <div className="bg-[#ECFDF5] rounded-3xl p-5 border border-emerald-200 space-y-3">
          <div className="text-xs font-bold uppercase tracking-wider text-[#1B4332]">
            Demo Role Accounts (Development Testing)
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
            {DEMO_ACCOUNTS.map((d) => (
              <button
                key={d.email}
                onClick={() => void quickDemoLogin(d.email)}
                className="text-xs font-semibold bg-white hover:bg-emerald-50 border border-emerald-200 text-[#1B4332] py-2 px-3 rounded-xl text-left"
              >
                {d.label}
              </button>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-2xl space-y-6">
      <div className="bg-white rounded-3xl p-6 border border-emerald-100 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-2xl bg-[#1B4332] text-[#A3E635] flex items-center justify-center">
            <UserCheck className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-xl font-extrabold text-[#1B4332]">{user.full_name}</h1>
            <div className="text-xs text-gray-600">{user.email} • Roles: {user.roles.join(", ")}</div>
          </div>
        </div>
        <button onClick={logout} className="inline-flex items-center gap-1.5 text-xs font-semibold border border-emerald-200 px-3.5 py-2 rounded-xl hover:bg-emerald-50">
          <LogOut className="w-4 h-4" /> Sign Out
        </button>
      </div>

      {notice && <div className="bg-emerald-50 border border-emerald-200 text-emerald-900 text-xs rounded-xl p-3">{notice}</div>}

      <form onSubmit={saveProfile} className="bg-white rounded-3xl p-6 border border-emerald-100 shadow-sm space-y-4">
        <h2 className="font-bold text-[#1B4332]">Location & Language Preferences</h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div>
            <label className="block text-xs font-semibold text-gray-600 mb-1">City</label>
            <input value={city} onChange={(e) => setCity(e.target.value)} className="w-full border border-emerald-200 rounded-xl px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-gray-600 mb-1">PIN Code</label>
            <input value={pinCode} onChange={(e) => setPinCode(e.target.value)} className="w-full border border-emerald-200 rounded-xl px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-gray-600 mb-1">Language</label>
            <select value={lang} onChange={(e) => setLang(e.target.value as LangCode)} className="w-full border border-emerald-200 rounded-xl px-3 py-2 text-sm bg-white">
              {SUPPORTED_LANGUAGES.map((l) => (
                <option key={l.code} value={l.code}>{l.nativeName} ({l.name})</option>
              ))}
            </select>
          </div>
        </div>
        <button type="submit" className="bg-[#1B4332] text-white font-semibold px-5 py-2.5 rounded-xl text-sm">
          Save Preferences
        </button>
      </form>

      <div className="bg-white rounded-3xl p-6 border border-emerald-100 shadow-sm space-y-3">
        <h2 className="font-bold text-[#1B4332] flex items-center gap-2">
          <ShieldAlert className="w-4 h-4 text-[#2D6A4F]" /> Privacy & DPDP Act, 2023 Controls
        </h2>
        <div className="flex flex-wrap gap-3">
          <button onClick={() => void exportDpdpData()} className="inline-flex items-center gap-2 bg-[#ECFDF5] border border-emerald-200 text-[#1B4332] text-xs font-bold px-4 py-2.5 rounded-xl">
            <Download className="w-4 h-4" /> Export My Personal Data (JSON)
          </button>
          <button onClick={() => void deleteAccount()} className="inline-flex items-center gap-2 bg-red-50 border border-red-200 text-red-700 text-xs font-bold px-4 py-2.5 rounded-xl">
            <Trash2 className="w-4 h-4" /> Delete & Anonymize Account
          </button>
        </div>
      </div>
    </div>
  );
}

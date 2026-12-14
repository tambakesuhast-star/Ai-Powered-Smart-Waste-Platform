import React, { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import {
  Activity,
  BookOpen,
  Bot,
  Camera,
  Globe,
  Home,
  Layers,
  Leaf,
  MapPin,
  Menu,
  Recycle,
  ShieldCheck,
  Store,
  Truck,
  User as UserIcon,
  Users,
  WifiOff,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { LangCode, SUPPORTED_LANGUAGES } from "../i18n/translations";
import WasteWiseAIDrawer from "./WasteWiseAIDrawer";

export default function AppShell({ children }: { children: React.ReactNode }) {
  const { pathname } = useLocation();
  const { user } = useAuth();
  const { lang, setLang, tr } = useLanguage();
  const [aiOpen, setAiOpen] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [isOnline, setIsOnline] = useState(() => navigator.onLine);

  React.useEffect(() => {
    const on = () => setIsOnline(true);
    const off = () => setIsOnline(false);
    window.addEventListener("online", on);
    window.addEventListener("offline", off);
    return () => {
      window.removeEventListener("online", on);
      window.removeEventListener("offline", off);
    };
  }, []);

  const navItems = [
    { path: "/", label: tr("navHome"), icon: Home },
    { path: "/scanner", label: tr("navScanner"), icon: Camera },
    { path: "/segregation", label: tr("navSegregation"), icon: Layers },
    { path: "/collections", label: tr("navCollection"), icon: Truck },
    { path: "/map", label: tr("navMap"), icon: MapPin },
    { path: "/marketplace", label: tr("navMarketplace"), icon: Store },
    { path: "/community", label: tr("navCommunity"), icon: Users },
    { path: "/education", label: tr("navEducation"), icon: BookOpen },
    { path: "/activity", label: tr("navActivity"), icon: Activity },
    { path: "/profile", label: tr("navProfile"), icon: UserIcon },
  ];

  const portalLinks = [
    { path: "/portal/collector", label: "Collector Ops", roles: ["collector"] },
    { path: "/portal/municipal", label: "Municipal Hub", roles: ["municipal", "admin"] },
    { path: "/portal/business", label: "Business / Org", roles: ["business", "admin"] },
    { path: "/portal/admin", label: "Admin Console", roles: ["admin"] },
  ].filter((p) => !user || p.roles.some((r) => user.roles.includes(r)) || p.path === "/portal/business");

  const mobilePrimary = [navItems[0], navItems[1], navItems[3], navItems[4], navItems[9]];

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-[#F9FBF9] text-[#1F2937]">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:flex-col lg:w-68 w-64 shrink-0 bg-[#1B4332] text-white min-h-screen sticky top-0 max-h-screen overflow-y-auto">
        <div className="p-5 border-b border-white/10">
          <Link to="/" className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-[#84CC16] text-[#1B4332] flex items-center justify-center shadow-sm">
              <Leaf className="w-6 h-6" />
            </div>
            <div>
              <div className="font-extrabold tracking-tight text-lg leading-tight">WASTEWISE</div>
              <div className="text-xs text-[#A7F3D0]">{tr("tagline")}</div>
            </div>
          </Link>
        </div>

        <nav className="flex-1 p-3 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.path;
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-colors ${
                  active
                    ? "bg-[#2D6A4F] text-white shadow-sm ring-1 ring-[#74C69D]/40"
                    : "text-emerald-100/90 hover:bg-white/10 hover:text-white"
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span className="truncate">{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="p-3 border-t border-white/10 space-y-1.5">
          <div className="px-3 text-[11px] uppercase tracking-wider text-emerald-300/80 font-semibold">
            Dedicated Portals
          </div>
          {portalLinks.map((p) => (
            <Link
              key={p.path}
              to={p.path}
              className="flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-medium text-emerald-100 hover:bg-white/10"
            >
              <ShieldCheck className="w-4 h-4 text-[#84CC16]" />
              {p.label}
            </Link>
          ))}
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0 pb-20 lg:pb-0">
        {/* Top Bar */}
        <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-emerald-100 px-4 lg:px-8 py-3 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileMenuOpen(true)}
              className="lg:hidden p-2 rounded-lg hover:bg-emerald-50 text-[#1B4332]"
              aria-label="Open navigation menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <Link to="/" className="lg:hidden flex items-center gap-2 font-bold text-[#1B4332]">
              <Recycle className="w-5 h-5 text-[#2D6A4F]" />
              <span>WASTEWISE</span>
            </Link>
            {!isOnline && (
              <span className="inline-flex items-center gap-1.5 text-xs bg-amber-100 text-amber-800 px-2.5 py-1 rounded-full font-medium">
                <WifiOff className="w-3.5 h-3.5" /> Offline Mode (Cached Guides Available)
              </span>
            )}
          </div>

          <div className="flex items-center gap-2.5">
            <div className="flex items-center gap-1.5 bg-[#ECFDF5] border border-emerald-200 rounded-xl px-2.5 py-1.5">
              <Globe className="w-4 h-4 text-[#2D6A4F]" />
              <select
                value={lang}
                onChange={(e) => setLang(e.target.value as LangCode)}
                aria-label="Select Language"
                className="bg-transparent text-xs font-medium text-[#1B4332] focus:outline-none"
              >
                {SUPPORTED_LANGUAGES.map((l) => (
                  <option key={l.code} value={l.code}>
                    {l.nativeName} ({l.name})
                  </option>
                ))}
              </select>
            </div>

            <button
              onClick={() => setAiOpen(true)}
              className="inline-flex items-center gap-2 bg-[#1B4332] hover:bg-[#2D6A4F] text-white text-xs sm:text-sm font-semibold px-3.5 py-2 rounded-xl shadow-sm transition-colors"
            >
              <Bot className="w-4 h-4 text-[#A3E635]" />
              <span className="hidden sm:inline">{tr("aiAssistantTitle")}</span>
            </button>

            <Link
              to="/profile"
              className="hidden sm:inline-flex items-center gap-2 text-xs font-semibold px-3 py-2 rounded-xl border border-emerald-200 text-[#1B4332] hover:bg-emerald-50"
            >
              <UserIcon className="w-4 h-4" />
              <span>{user ? user.full_name.split(" ")[0] : "Sign In"}</span>
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">{children}</main>
      </div>

      {/* Mobile Drawer Menu */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-black/40" onClick={() => setMobileMenuOpen(false)} />
          <div className="relative w-72 bg-[#1B4332] text-white h-full p-4 overflow-y-auto z-10">
            <div className="flex items-center justify-between mb-4 pb-3 border-b border-white/10">
              <div className="font-bold text-lg">WASTEWISE</div>
              <button onClick={() => setMobileMenuOpen(false)} aria-label="Close menu">
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="space-y-1">
              {navItems.map((item) => {
                const Icon = item.icon;
                return (
                  <Link
                    key={item.path}
                    to={item.path}
                    onClick={() => setMobileMenuOpen(false)}
                    className={`flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm ${
                      pathname === item.path ? "bg-[#2D6A4F] font-semibold" : "text-emerald-100"
                    }`}
                  >
                    <Icon className="w-4 h-4" />
                    {item.label}
                  </Link>
                );
              })}
              <div className="pt-4 mt-4 border-t border-white/10 text-xs uppercase text-emerald-300 px-3">
                Portals
              </div>
              {portalLinks.map((p) => (
                <Link
                  key={p.path}
                  to={p.path}
                  onClick={() => setMobileMenuOpen(false)}
                  className="flex items-center gap-2 px-3 py-2 text-sm text-emerald-100"
                >
                  <ShieldCheck className="w-4 h-4 text-[#A3E635]" />
                  {p.label}
                </Link>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Mobile Bottom Navigation Bar */}
      <nav className="lg:hidden fixed bottom-0 inset-x-0 z-30 bg-white border-t border-emerald-100 flex justify-around py-2 px-1">
        {mobilePrimary.map((item) => {
          const Icon = item.icon;
          const active = pathname === item.path;
          return (
            <Link
              key={item.path}
              to={item.path}
              className={`flex flex-col items-center gap-0.5 text-[11px] font-medium px-2 py-1 rounded-lg ${
                active ? "text-[#1B4332] font-bold" : "text-gray-500"
              }`}
            >
              <Icon className={`w-5 h-5 ${active ? "text-[#2D6A4F]" : ""}`} />
              <span className="truncate max-w-[64px]">{item.label.split(" ")[0]}</span>
            </Link>
          );
        })}
      </nav>

      <WasteWiseAIDrawer open={aiOpen} onClose={() => setAiOpen(false)} />
    </div>
  );
}

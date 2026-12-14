import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import {
  ArrowRight,
  BookOpen,
  Calendar,
  Camera,
  CheckCircle2,
  Leaf,
  MapPin,
  Recycle,
  ShieldCheck,
  Store,
  Truck,
  Users,
} from "lucide-react";
import { apiFetch } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";

export default function HomePage() {
  const { user } = useAuth();
  const { tr } = useLanguage();
  const city = user?.profile?.city || undefined;

  const { data: categories = [] } = useQuery({
    queryKey: ["waste-categories"],
    queryFn: () => apiFetch<any[]>("/waste/categories"),
  });

  const { data: facilities = [] } = useQuery({
    queryKey: ["home-facilities", city],
    queryFn: () => apiFetch<any[]>(`/facilities${city ? `?city=${encodeURIComponent(city)}` : ""}`),
  });

  const { data: slots = [] } = useQuery({
    queryKey: ["home-slots", city],
    queryFn: () => apiFetch<any[]>(`/collections/slots${city ? `?city=${encodeURIComponent(city)}` : ""}`),
  });

  const { data: campaigns = [] } = useQuery({
    queryKey: ["home-campaigns"],
    queryFn: () => apiFetch<any[]>("/campaigns"),
  });

  const { data: marketplace } = useQuery({
    queryKey: ["home-marketplace"],
    queryFn: () => apiFetch<any>("/marketplace/listings"),
  });

  const { data: articles = [] } = useQuery({
    queryKey: ["home-articles"],
    queryFn: () => apiFetch<any[]>("/education/articles"),
  });

  const { data: dashboard } = useQuery({
    queryKey: ["home-user-dashboard", user?.id],
    queryFn: () => apiFetch<any>("/users/dashboard"),
    enabled: Boolean(user),
  });

  return (
    <div className="space-y-8">
      {/* Hero Banner */}
      <motion.section
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        className="rounded-3xl bg-[#1B4332] text-white p-6 sm:p-10 shadow-lg relative overflow-hidden"
      >
        <div className="max-w-3xl relative z-10">
          <span className="inline-flex items-center gap-2 bg-white/10 text-[#A3E635] text-xs font-semibold px-3 py-1 rounded-full mb-4">
            <Leaf className="w-3.5 h-3.5" /> WASTEWISE • {tr("tagline")}
          </span>
          <h1 className="text-3xl sm:text-5xl font-extrabold tracking-tight leading-tight">
            {tr("heroTitle")}
          </h1>
          <p className="mt-4 text-emerald-100 text-base sm:text-lg max-w-2xl">
            {tr("heroSubtitle")}
          </p>
          <div className="mt-7 flex flex-wrap gap-3">
            <Link
              to="/scanner"
              className="inline-flex items-center gap-2 bg-[#84CC16] hover:bg-[#a3e635] text-[#1B4332] font-bold px-6 py-3.5 rounded-2xl shadow transition-colors text-sm sm:text-base"
            >
              <Camera className="w-5 h-5" />
              {tr("scanWasteCta")}
            </Link>
            <Link
              to="/collections"
              className="inline-flex items-center gap-2 bg-white/10 hover:bg-white/20 text-white border border-white/20 font-semibold px-6 py-3.5 rounded-2xl transition-colors text-sm sm:text-base"
            >
              <Truck className="w-5 h-5" />
              {tr("scheduleCollectionCta")}
            </Link>
          </div>
        </div>
        <Recycle className="hidden md:block absolute right-8 bottom-4 w-56 h-56 text-white/5" />
      </motion.section>

      {/* Real Personal / Recorded Summary (never fabricated) */}
      <section className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white rounded-2xl p-5 border border-emerald-100 shadow-sm">
          <div className="text-xs font-semibold uppercase tracking-wider text-[#2D6A4F]">
            Waste Management Overview
          </div>
          <div className="mt-2 text-lg font-bold text-[#1B4332]">
            {city ? `Personalized for ${city}` : "Aligned with India SWM Rules, 2016"}
          </div>
          <p className="mt-1 text-sm text-gray-600">
            Separate Wet (Green), Dry (Blue), and Domestic Hazardous/Sanitary waste at source for higher recovery.
          </p>
        </div>

        <div className="bg-white rounded-2xl p-5 border border-emerald-100 shadow-sm">
          <div className="text-xs font-semibold uppercase tracking-wider text-[#2D6A4F]">
            AI Waste Scanner
          </div>
          <div className="mt-2 text-lg font-bold text-[#1B4332]">Instant Bin & Prep Guidance</div>
          <p className="mt-1 text-sm text-gray-600">
            Snap or upload waste items to get bin guidance, safety precautions, and nearby drop-off options.
          </p>
          <Link to="/scanner" className="mt-3 inline-flex items-center gap-1 text-xs font-bold text-[#2D6A4F] hover:underline">
            Open Scanner <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        <div className="bg-[#ECFDF5] rounded-2xl p-5 border border-emerald-200 shadow-sm">
          <div className="text-xs font-semibold uppercase tracking-wider text-[#1B4332]">
            Recorded Activity & Impact
          </div>
          {user && dashboard ? (
            <>
              <div className="mt-2 text-2xl font-extrabold text-[#1B4332]">
                {dashboard.recorded_material_diverted_kg} kg diverted
              </div>
              <p className="mt-1 text-xs text-gray-700">
                {dashboard.total_items_scanned} scans • {dashboard.completed_pickups} completed pickups (from verified DB records).
              </p>
            </>
          ) : (
            <>
              <div className="mt-2 text-lg font-bold text-[#1B4332]">Verified Records Only</div>
              <p className="mt-1 text-xs text-gray-700">
                Sign in to track your real scanned items, scheduled pickups, and verified recycled quantities.
              </p>
            </>
          )}
        </div>
      </section>

      {/* Segregation Categories */}
      <section>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-bold text-[#1B4332]">Waste Segregation Categories</h2>
          <Link to="/segregation" className="text-sm font-semibold text-[#2D6A4F] hover:underline">
            Full Guide & Quiz →
          </Link>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {categories.map((cat) => (
            <div key={cat.id} className="bg-white rounded-2xl p-5 border border-emerald-100 shadow-sm flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-[#1F2937]">{cat.name}</span>
                  <span
                    className="text-[11px] font-bold text-white px-2.5 py-1 rounded-full"
                    style={{ backgroundColor: cat.bin_color }}
                  >
                    {cat.bin_label.split("(")[0].trim()}
                  </span>
                </div>
                <p className="mt-2 text-sm text-gray-600">{cat.description}</p>
              </div>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {cat.examples.slice(0, 3).map((ex: string, i: number) => (
                  <span key={i} className="text-xs bg-[#ECFDF5] text-[#1B4332] px-2.5 py-0.5 rounded-full">
                    {ex}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Nearby Facilities & Collection Services */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-2xl p-6 border border-emerald-100 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-bold text-[#1B4332] flex items-center gap-2">
              <MapPin className="w-5 h-5 text-[#2D6A4F]" /> Nearby Recycling Centres
            </h2>
            <Link to="/map" className="text-xs font-semibold text-[#2D6A4F] hover:underline">
              Open Map →
            </Link>
          </div>
          <div className="space-y-3">
            {facilities.slice(0, 3).map((f) => (
              <div key={f.id} className="p-3.5 rounded-xl bg-[#F9FBF9] border border-emerald-100">
                <div className="flex items-start justify-between gap-2">
                  <div className="font-semibold text-sm text-[#1F2937]">{f.name}</div>
                  <span className="text-[11px] px-2 py-0.5 rounded-full bg-emerald-100 text-[#1B4332] font-medium">
                    {f.verification_status}
                  </span>
                </div>
                <div className="text-xs text-gray-600 mt-1">{f.address}</div>
                <div className="text-[11px] text-gray-500 mt-1">Source: {f.source}</div>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-white rounded-2xl p-6 border border-emerald-100 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-bold text-[#1B4332] flex items-center gap-2">
              <Calendar className="w-5 h-5 text-[#2D6A4F]" /> Available Collection Slots
            </h2>
            <Link to="/collections" className="text-xs font-semibold text-[#2D6A4F] hover:underline">
              Schedule Pickup →
            </Link>
          </div>
          <div className="space-y-3">
            {slots.slice(0, 3).map((s) => (
              <div key={s.id} className="p-3.5 rounded-xl bg-[#F9FBF9] border border-emerald-100 flex items-center justify-between">
                <div>
                  <div className="font-semibold text-sm">{s.slot_date} • {s.time_window}</div>
                  <div className="text-xs text-gray-600">{s.provider_name} ({s.zone})</div>
                </div>
                <span className="text-xs font-bold text-[#2D6A4F] bg-[#ECFDF5] px-2.5 py-1 rounded-lg">
                  {s.remaining_capacity} left
                </span>
              </div>
            ))}
            {slots.length === 0 && (
              <p className="text-sm text-gray-500">No configured provider slots currently available in this filter.</p>
            )}
          </div>
        </div>
      </section>

      {/* Campaigns, Marketplace & Education */}
      <section className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-white rounded-2xl p-5 border border-emerald-100 shadow-sm">
          <h3 className="font-bold text-[#1B4332] flex items-center gap-2 mb-3">
            <Users className="w-4 h-4 text-[#2D6A4F]" /> Cleanliness Campaigns
          </h3>
          {campaigns.slice(0, 2).map((c) => (
            <div key={c.id} className="mb-3 last:mb-0">
              <div className="text-sm font-semibold">{c.title}</div>
              <div className="text-xs text-gray-600">{c.city} • {c.organizer_name}</div>
            </div>
          ))}
          <Link to="/community" className="mt-2 inline-block text-xs font-semibold text-[#2D6A4F] hover:underline">
            Join Community Events →
          </Link>
        </div>

        <div className="bg-white rounded-2xl p-5 border border-emerald-100 shadow-sm">
          <h3 className="font-bold text-[#1B4332] flex items-center gap-2 mb-3">
            <Store className="w-4 h-4 text-[#2D6A4F]" /> Recycling Opportunities
          </h3>
          {(marketplace?.listings || []).slice(0, 2).map((l: any) => (
            <div key={l.id} className="mb-3 last:mb-0">
              <div className="text-sm font-semibold">{l.title}</div>
              <div className="text-xs text-gray-600">{l.estimated_quantity_kg} kg • {l.city}</div>
            </div>
          ))}
          <Link to="/marketplace" className="mt-2 inline-block text-xs font-semibold text-[#2D6A4F] hover:underline">
            Explore Marketplace →
          </Link>
        </div>

        <div className="bg-white rounded-2xl p-5 border border-emerald-100 shadow-sm">
          <h3 className="font-bold text-[#1B4332] flex items-center gap-2 mb-3">
            <BookOpen className="w-4 h-4 text-[#2D6A4F]" /> Environmental Learning
          </h3>
          {articles.slice(0, 2).map((a) => (
            <div key={a.id} className="mb-3 last:mb-0">
              <div className="text-sm font-semibold">{a.title}</div>
              <div className="text-xs text-gray-600">{a.topic} • {a.reading_minutes} min read</div>
            </div>
          ))}
          <Link to="/education" className="mt-2 inline-block text-xs font-semibold text-[#2D6A4F] hover:underline">
            Read Guides →
          </Link>
        </div>
      </section>

      <div className="bg-[#ECFDF5] border border-emerald-200 rounded-2xl p-4 flex items-center gap-3 text-xs text-[#1B4332]">
        <ShieldCheck className="w-5 h-5 text-[#2D6A4F] shrink-0" />
        <span>
          <strong>Data Transparency:</strong> Sample facilities and collection slots are explicitly tagged. WasteWise respects your privacy under India&apos;s DPDP Act, 2023.
        </span>
      </div>
    </div>
  );
}

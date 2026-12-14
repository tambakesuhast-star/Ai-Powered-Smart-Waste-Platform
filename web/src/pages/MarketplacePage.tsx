import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, BadgeCheck, Flag, Plus, Store } from "lucide-react";
import { apiFetch } from "../lib/api";
import { useAuth } from "../context/AuthContext";

export default function MarketplacePage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [cityFilter, setCityFilter] = useState("");
  const [showCreate, setShowCreate] = useState(false);
  const [offerListingId, setOfferListingId] = useState<string | null>(null);
  const [offerMsg, setOfferMsg] = useState("");
  const [offerPrice, setOfferPrice] = useState("");
  const [notice, setNotice] = useState<string | null>(null);

  const [form, setForm] = useState({
    material_category: "Cardboard",
    title: "",
    description: "",
    estimated_quantity_kg: "25",
    pickup_or_delivery: "pickup",
    general_location: "",
    city: user?.profile?.city || "Bengaluru",
    asking_price_inr: "",
  });

  const { data } = useQuery({
    queryKey: ["marketplace-listings", cityFilter],
    queryFn: () =>
      apiFetch<any>(`/marketplace/listings${cityFilter ? `?city=${encodeURIComponent(cityFilter)}` : ""}`),
  });

  const { data: recyclers = [] } = useQuery({
    queryKey: ["marketplace-recyclers"],
    queryFn: () => apiFetch<any[]>("/marketplace/recyclers"),
  });

  const createListing = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/marketplace/listings", {
      method: "POST",
      body: JSON.stringify({
        ...form,
        estimated_quantity_kg: Number(form.estimated_quantity_kg),
        asking_price_inr: form.asking_price_inr ? Number(form.asking_price_inr) : null,
      }),
    });
    setShowCreate(false);
    setNotice("Recyclable material listing published.");
    await qc.invalidateQueries({ queryKey: ["marketplace-listings"] });
  };

  const sendOffer = async (listingId: string) => {
    await apiFetch(`/marketplace/listings/${listingId}/offers`, {
      method: "POST",
      body: JSON.stringify({
        offered_price_inr: offerPrice ? Number(offerPrice) : null,
        message: offerMsg,
      }),
    });
    setOfferListingId(null);
    setOfferMsg("");
    setOfferPrice("");
    setNotice("Offer submitted to the seller.");
    await qc.invalidateQueries({ queryKey: ["marketplace-listings"] });
  };

  const flagFraud = async (listingId: string) => {
    await apiFetch(`/marketplace/listings/${listingId}/report-fraud`, {
      method: "POST",
      body: JSON.stringify({ reason: "Suspicious or inaccurate listing reported by user" }),
    });
    setNotice("Listing flagged for safety review.");
    await qc.invalidateQueries({ queryKey: ["marketplace-listings"] });
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-[#1B4332]">Recycle & Scrap Marketplace</h1>
          <p className="text-sm text-gray-600 mt-1">
            Connect households & apartments directly with verified recyclers and scrap dealers.
          </p>
        </div>
        {user && (
          <button
            onClick={() => setShowCreate(!showCreate)}
            className="inline-flex items-center gap-2 bg-[#1B4332] hover:bg-[#2D6A4F] text-white font-semibold px-4 py-2.5 rounded-xl text-sm"
          >
            <Plus className="w-4 h-4" /> List Recyclables
          </button>
        )}
      </div>

      {/* Safety & Payment Disclaimer */}
      <div className="bg-amber-50 border border-amber-200 rounded-2xl p-4 text-xs text-amber-900 flex items-start gap-2.5">
        <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
        <div>
          <strong>Marketplace Safety Notice:</strong> {data?.pricing_disclaimer || "Prices are seller-submitted only."} Online payment processing is currently{" "}
          <strong>{data?.payment_processing_enabled ? "enabled" : "disabled"}</strong> pending payment gateway & KYC configuration.
        </div>
      </div>

      {notice && <div className="bg-emerald-50 border border-emerald-200 text-emerald-900 text-xs rounded-xl p-3">{notice}</div>}

      {showCreate && (
        <form onSubmit={createListing} className="bg-white rounded-3xl p-6 border border-emerald-200 shadow-sm space-y-4">
          <h2 className="font-bold text-[#1B4332]">Create Material Listing</h2>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <select
              value={form.material_category}
              onChange={(e) => setForm({ ...form, material_category: e.target.value })}
              className="border border-emerald-200 rounded-xl px-3 py-2 text-sm bg-white"
            >
              {["Newspapers", "Cardboard", "Plastic bottles", "Metal scrap", "Electronic waste", "Reusable household materials"].map((m) => (
                <option key={m} value={m}>{m}</option>
              ))}
            </select>
            <input
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              placeholder="Listing title"
              required
              className="border border-emerald-200 rounded-xl px-3 py-2 text-sm"
            />
            <input
              type="number"
              value={form.estimated_quantity_kg}
              onChange={(e) => setForm({ ...form, estimated_quantity_kg: e.target.value })}
              placeholder="Quantity (kg)"
              required
              className="border border-emerald-200 rounded-xl px-3 py-2 text-sm"
            />
          </div>
          <textarea
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
            placeholder="Describe condition, packaging, and pickup notes"
            required
            rows={2}
            className="w-full border border-emerald-200 rounded-xl px-3 py-2 text-sm"
          />
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <input
              value={form.general_location}
              onChange={(e) => setForm({ ...form, general_location: e.target.value })}
              placeholder="Neighbourhood / Area"
              required
              className="border border-emerald-200 rounded-xl px-3 py-2 text-sm"
            />
            <input
              value={form.city}
              onChange={(e) => setForm({ ...form, city: e.target.value })}
              placeholder="City"
              required
              className="border border-emerald-200 rounded-xl px-3 py-2 text-sm"
            />
            <input
              type="number"
              value={form.asking_price_inr}
              onChange={(e) => setForm({ ...form, asking_price_inr: e.target.value })}
              placeholder="Optional asking price (INR)"
              className="border border-emerald-200 rounded-xl px-3 py-2 text-sm"
            />
          </div>
          <button type="submit" className="bg-[#1B4332] text-white font-bold px-5 py-2.5 rounded-xl text-sm">
            Publish Listing
          </button>
        </form>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-4">
          <input
            value={cityFilter}
            onChange={(e) => setCityFilter(e.target.value)}
            placeholder="Filter listings by city..."
            className="w-full sm:w-72 border border-emerald-200 bg-white rounded-xl px-3.5 py-2 text-sm"
          />
          {(data?.listings || []).map((l: any) => (
            <div key={l.id} className="bg-white rounded-2xl p-5 border border-emerald-100 shadow-sm space-y-2.5">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="text-[11px] font-bold uppercase text-[#2D6A4F] bg-[#ECFDF5] px-2.5 py-0.5 rounded-full">
                    {l.material_category}
                  </span>
                  <h3 className="text-base font-bold text-[#1B4332] mt-1">{l.title}</h3>
                </div>
                <div className="text-right">
                  <div className="text-sm font-extrabold text-[#1B4332]">{l.estimated_quantity_kg} kg</div>
                  <div className="text-xs text-gray-500">
                    {l.asking_price_inr != null ? `₹${l.asking_price_inr} (Seller est.)` : "Open to offers"}
                  </div>
                </div>
              </div>
              <p className="text-sm text-gray-700">{l.description}</p>
              <div className="text-xs text-gray-500">
                {l.general_location}, {l.city} • {l.pickup_or_delivery} • {l.offer_count} offers
              </div>

              {user && (
                <div className="flex flex-wrap gap-3 pt-1">
                  <button
                    onClick={() => setOfferListingId(offerListingId === l.id ? null : l.id)}
                    className="text-xs font-semibold bg-[#1B4332] text-white px-3.5 py-1.5 rounded-lg"
                  >
                    Submit Offer
                  </button>
                  <button
                    onClick={() => void flagFraud(l.id)}
                    className="inline-flex items-center gap-1 text-xs text-red-600 hover:underline"
                  >
                    <Flag className="w-3.5 h-3.5" /> Report Fraud
                  </button>
                </div>
              )}

              {offerListingId === l.id && (
                <div className="pt-2 border-t border-emerald-100 flex flex-wrap gap-2">
                  <input
                    type="number"
                    value={offerPrice}
                    onChange={(e) => setOfferPrice(e.target.value)}
                    placeholder="Offer ₹ (optional)"
                    className="border border-emerald-200 rounded-lg px-2.5 py-1.5 text-xs w-32"
                  />
                  <input
                    value={offerMsg}
                    onChange={(e) => setOfferMsg(e.target.value)}
                    placeholder="Message & pickup timing..."
                    className="flex-1 border border-emerald-200 rounded-lg px-2.5 py-1.5 text-xs"
                  />
                  <button
                    onClick={() => void sendOffer(l.id)}
                    className="bg-[#2D6A4F] text-white text-xs font-semibold px-3 py-1.5 rounded-lg"
                  >
                    Send
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>

        <div className="bg-white rounded-3xl p-5 border border-emerald-100 shadow-sm h-fit space-y-3">
          <h2 className="font-bold text-[#1B4332] flex items-center gap-2">
            <Store className="w-4 h-4 text-[#2D6A4F]" /> Registered Recyclers
          </h2>
          {recyclers.map((r: any) => (
            <div key={r.id} className="p-3.5 rounded-xl bg-[#F9FBF9] border border-emerald-100 space-y-1">
              <div className="flex items-center justify-between gap-2">
                <span className="font-bold text-sm text-[#1F2937]">{r.business_name}</span>
                {r.is_verified && (
                  <span className="inline-flex items-center gap-1 text-[11px] font-bold text-emerald-800 bg-emerald-100 px-2 py-0.5 rounded-full">
                    <BadgeCheck className="w-3.5 h-3.5" /> Verified
                  </span>
                )}
              </div>
              <div className="text-xs text-gray-600">{r.city} ({r.pin_code}) • {r.service_radius_km} km radius</div>
              <div className="text-[11px] text-gray-500">Accepts: {r.accepted_materials.join(", ")}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

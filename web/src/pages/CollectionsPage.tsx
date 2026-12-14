import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { AlertCircle, CheckCircle2, Clock, Flag, Truck } from "lucide-react";
import { apiFetch } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { Link } from "react-router-dom";

const COLLECTION_CATEGORIES = [
  "Household dry waste",
  "Recyclable materials",
  "E-waste",
  "Bulky household waste",
  "Garden waste",
  "Construction debris",
];

const REPORT_CATEGORIES = [
  { id: "illegal_dumping", label: "Illegal dumping" },
  { id: "overflowing_bins", label: "Overflowing bins" },
  { id: "uncollected_garbage", label: "Uncollected garbage" },
  { id: "open_burning", label: "Open waste burning" },
  { id: "construction_dumping", label: "Construction waste dumping" },
  { id: "public_pollution", label: "Public area pollution" },
  { id: "damaged_bins", label: "Damaged community bins" },
];

const schema = z.object({
  slot_id: z.string().min(1, "Select an available provider slot"),
  waste_category: z.string().min(1),
  estimated_quantity_kg: z.coerce.number().positive("Enter weight in kg"),
  pickup_address: z.string().min(5, "Enter full pickup address"),
  city: z.string().min(2),
  pin_code: z.string().min(4, "Enter valid PIN code"),
  instructions: z.string().optional(),
});

type FormValues = z.infer<typeof schema>;

export default function CollectionsPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [tab, setTab] = useState<"pickup" | "report">("pickup");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Smart report state
  const [repCat, setRepCat] = useState("illegal_dumping");
  const [repDesc, setRepDesc] = useState("");
  const [repCity, setRepCity] = useState(user?.profile?.city || "Bengaluru");
  const [repLoc, setRepLoc] = useState("");
  const [repPhoto, setRepPhoto] = useState<File | null>(null);
  const [repResponse, setRepResponse] = useState<any | null>(null);

  const { data: slots = [] } = useQuery({
    queryKey: ["collection-slots"],
    queryFn: () => apiFetch<any[]>("/collections/slots"),
  });

  const { data: myCollections = [] } = useQuery({
    queryKey: ["my-collections", user?.id],
    queryFn: () => apiFetch<any[]>("/collections"),
    enabled: Boolean(user),
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      waste_category: "Recyclable materials",
      estimated_quantity_kg: 5,
      city: user?.profile?.city || "Bengaluru",
      pin_code: user?.profile?.pin_code || "560038",
    },
  });

  const onSubmitCollection = async (vals: FormValues) => {
    setError(null);
    setMessage(null);
    try {
      const created = await apiFetch<any>("/collections", {
        method: "POST",
        body: JSON.stringify({
          slot_id: vals.slot_id,
          pickup_address: vals.pickup_address,
          city: vals.city,
          pin_code: vals.pin_code,
          instructions: vals.instructions,
          items: [{ waste_category: vals.waste_category, estimated_quantity_kg: vals.estimated_quantity_kg }],
        }),
      });
      setMessage(`Collection scheduled! Tracking code: ${created.tracking_code}`);
      reset();
      await qc.invalidateQueries({ queryKey: ["my-collections"] });
      await qc.invalidateQueries({ queryKey: ["collection-slots"] });
    } catch (err: any) {
      setError(err.message);
    }
  };

  const cancelRequest = async (id: string) => {
    const fd = new FormData();
    fd.append("reason", "Cancelled by resident");
    await apiFetch(`/collections/${id}/cancel`, { method: "POST", body: fd });
    await qc.invalidateQueries({ queryKey: ["my-collections"] });
  };

  const submitWasteReport = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setRepResponse(null);
    try {
      const fd = new FormData();
      fd.append("category", repCat);
      fd.append("description", repDesc);
      fd.append("city", repCity);
      if (repLoc) fd.append("location_description", repLoc);
      if (repPhoto) fd.append("photo", repPhoto);
      const res = await apiFetch<any>("/reports", { method: "POST", body: fd });
      setRepResponse(res);
      setRepDesc("");
      setRepPhoto(null);
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-[#1B4332]">Collection & Issue Reporting</h1>
          <p className="text-sm text-gray-600 mt-1">
            Schedule pickups using configured provider slots or report public waste issues with tracking IDs.
          </p>
        </div>
        <div className="flex bg-white border border-emerald-200 rounded-2xl p-1">
          <button
            onClick={() => setTab("pickup")}
            className={`px-4 py-2 rounded-xl text-sm font-semibold ${tab === "pickup" ? "bg-[#1B4332] text-white" : "text-gray-600"}`}
          >
            Schedule Pickup
          </button>
          <button
            onClick={() => setTab("report")}
            className={`px-4 py-2 rounded-xl text-sm font-semibold ${tab === "report" ? "bg-[#1B4332] text-white" : "text-gray-600"}`}
          >
            Report Waste Issue
          </button>
        </div>
      </div>

      {!user && (
        <div className="bg-amber-50 border border-amber-200 rounded-2xl p-4 text-sm text-amber-900 flex items-center justify-between">
          <span>Please sign in to schedule waste collections or submit tracked civic reports.</span>
          <Link to="/profile" className="bg-[#1B4332] text-white px-4 py-2 rounded-xl font-semibold text-xs">
            Sign In / Demo Login
          </Link>
        </div>
      )}

      {tab === "pickup" ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <form onSubmit={handleSubmit(onSubmitCollection)} className="bg-white rounded-3xl p-6 border border-emerald-100 shadow-sm space-y-4">
            <h2 className="text-lg font-bold text-[#1B4332] flex items-center gap-2">
              <Truck className="w-5 h-5 text-[#2D6A4F]" /> New Pickup Request
            </h2>

            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Available Configured Slots</label>
              <select {...register("slot_id")} className="w-full border border-emerald-200 rounded-xl px-3 py-2.5 text-sm bg-white">
                <option value="">-- Select available date & slot --</option>
                {slots.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.slot_date} ({s.time_window}) — {s.city} / {s.zone} [{s.remaining_capacity} left]
                    {s.is_sample ? " (Sample)" : ""}
                  </option>
                ))}
              </select>
              {errors.slot_id && <p className="text-xs text-red-600 mt-1">{errors.slot_id.message}</p>}
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Waste Category</label>
                <select {...register("waste_category")} className="w-full border border-emerald-200 rounded-xl px-3 py-2.5 text-sm bg-white">
                  {COLLECTION_CATEGORIES.map((c) => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Estimated Quantity (kg)</label>
                <input type="number" step="0.5" {...register("estimated_quantity_kg")} className="w-full border border-emerald-200 rounded-xl px-3 py-2.5 text-sm" />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Pickup Address</label>
              <input {...register("pickup_address")} placeholder="Apartment / House No, Street, Landmark" className="w-full border border-emerald-200 rounded-xl px-3 py-2.5 text-sm" />
              {errors.pickup_address && <p className="text-xs text-red-600 mt-1">{errors.pickup_address.message}</p>}
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">City</label>
                <input {...register("city")} className="w-full border border-emerald-200 rounded-xl px-3 py-2.5 text-sm" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">PIN Code</label>
                <input {...register("pin_code")} className="w-full border border-emerald-200 rounded-xl px-3 py-2.5 text-sm" />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Instructions (Optional)</label>
              <textarea {...register("instructions")} rows={2} placeholder="Gate code, basement dry-waste room, etc." className="w-full border border-emerald-200 rounded-xl px-3 py-2 text-sm" />
            </div>

            {message && <div className="text-sm bg-emerald-50 border border-emerald-200 text-emerald-900 p-3 rounded-xl flex items-center gap-2"><CheckCircle2 className="w-4 h-4" />{message}</div>}
            {error && <div className="text-sm bg-red-50 border border-red-200 text-red-700 p-3 rounded-xl flex items-center gap-2"><AlertCircle className="w-4 h-4" />{error}</div>}

            <button
              type="submit"
              disabled={!user || isSubmitting}
              className="w-full bg-[#1B4332] hover:bg-[#2D6A4F] text-white font-bold py-3.5 rounded-2xl disabled:opacity-50"
            >
              {isSubmitting ? "Scheduling..." : "Confirm Collection Request"}
            </button>
          </form>

          {/* Request Tracker */}
          <div className="bg-white rounded-3xl p-6 border border-emerald-100 shadow-sm space-y-4">
            <h2 className="text-lg font-bold text-[#1B4332] flex items-center gap-2">
              <Clock className="w-5 h-5 text-[#2D6A4F]" /> My Collection Requests
            </h2>
            <div className="space-y-3">
              {myCollections.map((c: any) => (
                <div key={c.id} className="p-4 rounded-2xl bg-[#F9FBF9] border border-emerald-100 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-sm text-[#1B4332]">{c.tracking_code}</span>
                    <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-emerald-100 text-[#1B4332]">{c.status}</span>
                  </div>
                  <div className="text-xs text-gray-700">
                    {c.preferred_date} ({c.time_slot}) • {c.pickup_address}, {c.city}
                  </div>
                  <div className="text-xs text-gray-600">
                    Items: {c.items.map((i: any) => `${i.waste_category} (${i.estimated_quantity_kg} kg)`).join(", ")}
                  </div>
                  {!["Picked up", "Completed", "Cancelled"].includes(c.status) && (
                    <button onClick={() => void cancelRequest(c.id)} className="text-xs text-red-600 font-semibold hover:underline">
                      Cancel Request
                    </button>
                  )}
                </div>
              ))}
              {myCollections.length === 0 && (
                <p className="text-sm text-gray-500">No collection requests yet.</p>
              )}
            </div>
          </div>
        </div>
      ) : (
        <form onSubmit={submitWasteReport} className="bg-white rounded-3xl p-6 border border-emerald-100 shadow-sm max-w-2xl space-y-4">
          <h2 className="text-lg font-bold text-[#1B4332] flex items-center gap-2">
            <Flag className="w-5 h-5 text-[#2D6A4F]" /> Smart Waste Issue Report
          </h2>
          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">Issue Category</label>
            <select value={repCat} onChange={(e) => setRepCat(e.target.value)} className="w-full border border-emerald-200 rounded-xl px-3 py-2.5 text-sm bg-white">
              {REPORT_CATEGORIES.map((c) => (
                <option key={c.id} value={c.id}>{c.label}</option>
              ))}
            </select>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">City</label>
              <input value={repCity} onChange={(e) => setRepCity(e.target.value)} required className="w-full border border-emerald-200 rounded-xl px-3 py-2.5 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Location / Landmark</label>
              <input value={repLoc} onChange={(e) => setRepLoc(e.target.value)} placeholder="Near bus stop / ward road" className="w-full border border-emerald-200 rounded-xl px-3 py-2.5 text-sm" />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">Description</label>
            <textarea value={repDesc} onChange={(e) => setRepDesc(e.target.value)} required rows={3} className="w-full border border-emerald-200 rounded-xl px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">Photograph (Optional)</label>
            <input type="file" accept="image/*" onChange={(e) => setRepPhoto(e.target.files?.[0] || null)} className="text-xs" />
          </div>

          {repResponse && (
            <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-3 text-xs text-emerald-900 space-y-1">
              <div><strong>Tracking ID:</strong> {repResponse.tracking_id} ({repResponse.status})</div>
              <div>{repResponse.integration_notice}</div>
            </div>
          )}

          <button type="submit" disabled={!user} className="bg-[#1B4332] hover:bg-[#2D6A4F] text-white font-bold px-6 py-3 rounded-2xl disabled:opacity-50">
            Submit Issue Report
          </button>
        </form>
      )}
    </div>
  );
}

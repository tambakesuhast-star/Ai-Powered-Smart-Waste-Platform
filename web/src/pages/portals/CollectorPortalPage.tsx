import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Camera, CheckCircle2, Truck } from "lucide-react";
import PortalShell from "../../components/PortalShell";
import { apiFetch } from "../../lib/api";
import { useAuth } from "../../context/AuthContext";
import { Link } from "react-router-dom";

export default function CollectorPortalPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const isCollector = user?.roles.includes("collector");

  const { data: profile } = useQuery({
    queryKey: ["collector-me", user?.id],
    queryFn: () => apiFetch<any>("/collectors/me"),
    enabled: Boolean(isCollector),
  });

  const { data: assignments = [] } = useQuery({
    queryKey: ["collector-assignments", user?.id],
    queryFn: () => apiFetch<any[]>("/collectors/assignments"),
    enabled: Boolean(isCollector),
  });

  const acceptWork = async (requestId: string) => {
    setError(null);
    await apiFetch(`/collectors/assignments/${requestId}/accept`, { method: "POST" });
    setNotice("Assignment accepted.");
    await qc.invalidateQueries({ queryKey: ["collector-assignments"] });
  };

  const updateStatus = async (requestId: string, newStatus: string, missedReason?: string) => {
    setError(null);
    await apiFetch(`/collectors/assignments/${requestId}/status`, {
      method: "POST",
      body: JSON.stringify({ new_status: newStatus, missed_reason: missedReason }),
    });
    setNotice(`Status updated to ${newStatus}.`);
    await qc.invalidateQueries({ queryKey: ["collector-assignments"] });
  };

  const uploadConfirmation = async (requestId: string, file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("note", "Pickup completed with photo proof");
    await apiFetch(`/collectors/assignments/${requestId}/confirmation-photo`, { method: "POST", body: fd });
    setNotice("Confirmation photo uploaded & pickup marked Completed.");
    await qc.invalidateQueries({ queryKey: ["collector-assignments"] });
  };

  return (
    <PortalShell title="Collector Portal" subtitle="Authorized Pickup Assignments & Route Updates">
      {!isCollector ? (
        <div className="bg-white rounded-3xl p-8 border border-emerald-100 space-y-3">
          <h1 className="text-xl font-bold text-[#1B4332]">Collector Role Required</h1>
          <p className="text-sm text-gray-600">
            Sign in with a verified collector account (e.g., <code>collector@wastewise.in</code> on the Profile page) to access assigned pickups.
          </p>
          <Link to="/profile" className="inline-block bg-[#1B4332] text-white text-xs font-semibold px-4 py-2 rounded-xl">
            Go to Sign In
          </Link>
        </div>
      ) : (
        <div className="space-y-6">
          {profile && (
            <div className="bg-white rounded-2xl p-5 border border-emerald-100 flex flex-wrap items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                <Truck className="w-8 h-8 text-[#2D6A4F]" />
                <div>
                  <div className="font-bold text-[#1B4332]">Collector {profile.employee_code}</div>
                  <div className="text-xs text-gray-600">
                    Zone: {profile.assigned_zone} • City: {profile.city} • Vehicle: {profile.vehicle_number || "N/A"}
                  </div>
                </div>
              </div>
              <span className="text-xs font-bold bg-emerald-100 text-[#1B4332] px-3 py-1 rounded-full">
                Role-Protected Access
              </span>
            </div>
          )}

          {notice && <div className="bg-emerald-50 border border-emerald-200 text-emerald-900 text-xs p-3 rounded-xl">{notice}</div>}
          {error && <div className="bg-red-50 border border-red-200 text-red-700 text-xs p-3 rounded-xl">{error}</div>}

          <div className="space-y-4">
            <h2 className="text-lg font-bold text-[#1B4332]">My Assigned Collection Requests</h2>
            {assignments.map((a: any) => {
              const r = a.request;
              return (
                <div key={a.assignment_id} className="bg-white rounded-2xl p-5 border border-emerald-100 shadow-sm space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="font-bold text-[#1B4332]">{r.tracking_code} • {r.preferred_date} ({r.time_slot})</div>
                    <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-emerald-100 text-[#1B4332]">{r.status}</span>
                  </div>
                  <div className="text-sm text-gray-700">{r.pickup_address}, {r.city} ({r.pin_code})</div>
                  <div className="text-xs text-gray-600">
                    Waste: {r.items.map((i: any) => `${i.waste_category} (${i.estimated_quantity_kg} kg)`).join(", ")}
                  </div>
                  {a.route_notes && <div className="text-xs text-emerald-800 bg-[#ECFDF5] p-2.5 rounded-lg">Route Note: {a.route_notes}</div>}

                  <div className="flex flex-wrap gap-2 pt-1">
                    {!a.accepted_at && (
                      <button onClick={() => void acceptWork(r.id)} className="bg-[#1B4332] text-white text-xs font-semibold px-3.5 py-2 rounded-xl">
                        Accept Assignment
                      </button>
                    )}
                    <button onClick={() => void updateStatus(r.id, "Picked up")} className="bg-[#2D6A4F] text-white text-xs font-semibold px-3.5 py-2 rounded-xl">
                      Mark Picked Up
                    </button>
                    <button onClick={() => void updateStatus(r.id, "Completed")} className="inline-flex items-center gap-1 bg-emerald-700 text-white text-xs font-semibold px-3.5 py-2 rounded-xl">
                      <CheckCircle2 className="w-3.5 h-3.5" /> Mark Completed
                    </button>
                    <button
                      onClick={() => void updateStatus(r.id, "Pending review", "Resident unavailable / missed pickup")}
                      className="bg-amber-100 text-amber-900 text-xs font-semibold px-3.5 py-2 rounded-xl"
                    >
                      Report Missed Pickup
                    </button>
                    <label className="inline-flex items-center gap-1 bg-[#ECFDF5] border border-emerald-200 text-[#1B4332] text-xs font-semibold px-3.5 py-2 rounded-xl cursor-pointer">
                      <Camera className="w-3.5 h-3.5" /> Upload Confirmation Photo
                      <input
                        type="file"
                        accept="image/*"
                        className="hidden"
                        onChange={(e) => {
                          const f = e.target.files?.[0];
                          if (f) void uploadConfirmation(r.id, f);
                        }}
                      />
                    </label>
                  </div>
                </div>
              );
            })}
            {assignments.length === 0 && (
              <div className="bg-white rounded-2xl p-6 border border-emerald-100 text-sm text-gray-500">
                No pickups currently assigned to you.
              </div>
            )}
          </div>
        </div>
      )}
    </PortalShell>
  );
}

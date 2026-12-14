import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import PortalShell from "../../components/PortalShell";
import { apiFetch } from "../../lib/api";
import { useAuth } from "../../context/AuthContext";

export default function MunicipalPortalPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const isStaff = user?.roles.some((r) => r === "municipal" || r === "admin");
  const [selectedCollector, setSelectedCollector] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState<string | null>(null);

  const { data: analytics } = useQuery({
    queryKey: ["muni-analytics", user?.id],
    queryFn: () => apiFetch<any>("/analytics/municipal"),
    enabled: Boolean(isStaff),
  });

  const { data: collections = [] } = useQuery({
    queryKey: ["muni-collections", user?.id],
    queryFn: () => apiFetch<any[]>("/admin/collections"),
    enabled: Boolean(isStaff),
  });

  const { data: collectors = [] } = useQuery({
    queryKey: ["muni-collectors", user?.id],
    queryFn: () => apiFetch<any[]>("/admin/collectors"),
    enabled: Boolean(isStaff),
  });

  const { data: reports = [] } = useQuery({
    queryKey: ["muni-reports", user?.id],
    queryFn: () => apiFetch<any[]>("/admin/reports"),
    enabled: Boolean(isStaff),
  });

  const assignCollector = async (requestId: string) => {
    const collectorId = selectedCollector[requestId] || collectors[0]?.id;
    if (!collectorId) return;
    await apiFetch(`/admin/collections/${requestId}/assign`, {
      method: "POST",
      body: JSON.stringify({ collector_id: collectorId }),
    });
    setNotice("Collector assigned to pickup request.");
    await qc.invalidateQueries({ queryKey: ["muni-collections"] });
    await qc.invalidateQueries({ queryKey: ["muni-analytics"] });
  };

  const updateReport = async (reportId: string, status: string) => {
    await apiFetch(`/reports/${reportId}/status?new_status=${encodeURIComponent(status)}`, { method: "PATCH" });
    setNotice(`Report status updated to ${status}.`);
    await qc.invalidateQueries({ queryKey: ["muni-reports"] });
    await qc.invalidateQueries({ queryKey: ["muni-analytics"] });
  };

  return (
    <PortalShell title="Municipal Dashboard" subtitle="City Waste Operations, Assignments & Analytics">
      {!isStaff ? (
        <div className="bg-white rounded-3xl p-8 border border-emerald-100 space-y-3">
          <h1 className="text-xl font-bold text-[#1B4332]">Municipal Staff Access Required</h1>
          <p className="text-sm text-gray-600">
            Sign in with a municipal or admin account (e.g., <code>municipal@wastewise.in</code>) to manage operations.
          </p>
          <Link to="/profile" className="inline-block bg-[#1B4332] text-white text-xs font-semibold px-4 py-2 rounded-xl">
            Sign In
          </Link>
        </div>
      ) : (
        <div className="space-y-6">
          <div className="bg-[#ECFDF5] border border-emerald-200 rounded-2xl p-3.5 text-xs text-[#1B4332]">
            {analytics?.data_integrity_note} (Sample records included: {analytics?.sample_records_included ?? 0})
          </div>
          {notice && <div className="bg-emerald-50 border border-emerald-200 text-emerald-900 text-xs p-3 rounded-xl">{notice}</div>}

          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              { label: "Total Requests", value: analytics?.collections?.total ?? 0 },
              { label: "Pending Pickups", value: analytics?.collections?.pending ?? 0 },
              { label: "Completed Pickups", value: analytics?.collections?.completed ?? 0 },
              { label: "Completion Rate", value: `${analytics?.collections?.completion_rate_pct ?? 0}%` },
            ].map((k, idx) => (
              <div key={idx} className="bg-white rounded-2xl p-5 border border-emerald-100 shadow-sm">
                <div className="text-xs text-gray-500 font-semibold">{k.label}</div>
                <div className="text-2xl font-extrabold text-[#1B4332] mt-1">{k.value}</div>
              </div>
            ))}
          </div>

          {/* Collection Requests Management */}
          <div className="bg-white rounded-3xl p-6 border border-emerald-100 shadow-sm space-y-3">
            <h2 className="font-bold text-[#1B4332]">Collection Requests & Collector Assignment</h2>
            {collections.map((c: any) => (
              <div key={c.id} className="p-4 rounded-2xl bg-[#F9FBF9] border border-emerald-100 flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="font-bold text-sm text-[#1B4332]">{c.tracking_code} • {c.status}</div>
                  <div className="text-xs text-gray-600">{c.city} ({c.pin_code}) • {c.preferred_date} {c.time_slot}</div>
                </div>
                <div className="flex items-center gap-2">
                  <select
                    value={selectedCollector[c.id] || collectors[0]?.id || ""}
                    onChange={(e) => setSelectedCollector((p) => ({ ...p, [c.id]: e.target.value }))}
                    className="border border-emerald-200 rounded-xl px-2.5 py-1.5 text-xs bg-white"
                  >
                    {collectors.map((col: any) => (
                      <option key={col.id} value={col.id}>{col.name} ({col.assigned_zone})</option>
                    ))}
                  </select>
                  <button
                    onClick={() => void assignCollector(c.id)}
                    className="bg-[#1B4332] text-white text-xs font-semibold px-3 py-1.5 rounded-xl"
                  >
                    Assign
                  </button>
                </div>
              </div>
            ))}
            {collections.length === 0 && <p className="text-sm text-gray-500">No collection requests logged yet.</p>}
          </div>

          {/* Citizen Waste Reports */}
          <div className="bg-white rounded-3xl p-6 border border-emerald-100 shadow-sm space-y-3">
            <h2 className="font-bold text-[#1B4332]">Citizen Waste Issue Reports</h2>
            {reports.map((r: any) => (
              <div key={r.id} className="p-4 rounded-2xl bg-[#F9FBF9] border border-emerald-100 flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="font-bold text-sm text-[#1B4332]">{r.tracking_id} • {r.category} ({r.status})</div>
                  <div className="text-xs text-gray-600">{r.description} — {r.city}</div>
                </div>
                <div className="flex gap-2">
                  {["Under review", "In progress", "Resolved"].map((st) => (
                    <button
                      key={st}
                      onClick={() => void updateReport(r.id, st)}
                      className="text-xs bg-white border border-emerald-200 hover:bg-emerald-50 px-2.5 py-1.5 rounded-lg font-medium"
                    >
                      {st}
                    </button>
                  ))}
                </div>
              </div>
            ))}
            {reports.length === 0 && <p className="text-sm text-gray-500">No citizen waste reports yet.</p>}
          </div>
        </div>
      )}
    </PortalShell>
  );
}

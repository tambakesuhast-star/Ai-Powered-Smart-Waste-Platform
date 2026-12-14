import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, FileText, Plus } from "lucide-react";
import { Link } from "react-router-dom";
import PortalShell from "../../components/PortalShell";
import { apiFetch, getStoredTokens } from "../../lib/api";
import { useAuth } from "../../context/AuthContext";

export default function BusinessPortalPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [selectedOrgId, setSelectedOrgId] = useState<string>("");
  const [orgForm, setOrgForm] = useState({ name: "", org_type: "apartment", city: "Bengaluru", pin_code: "560034" });
  const [recForm, setRecForm] = useState({
    recorded_date: "2026-12-12",
    waste_category: "wet_waste",
    quantity_kg: "35",
    disposal_method: "composted",
    segregation_compliant: true,
  });

  const { data: orgs = [] } = useQuery({
    queryKey: ["biz-orgs", user?.id],
    queryFn: () => apiFetch<any[]>("/business/organizations"),
    enabled: Boolean(user),
  });

  const activeOrgId = selectedOrgId || orgs[0]?.id || "";

  const { data: recordsData } = useQuery({
    queryKey: ["biz-records", activeOrgId],
    queryFn: () => apiFetch<any>(`/business/organizations/${activeOrgId}/records`),
    enabled: Boolean(activeOrgId),
  });

  const createOrg = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await apiFetch<any>("/business/organizations", {
      method: "POST",
      body: JSON.stringify(orgForm),
    });
    setSelectedOrgId(res.id);
    setOrgForm({ name: "", org_type: "apartment", city: "Bengaluru", pin_code: "560034" });
    await qc.invalidateQueries({ queryKey: ["biz-orgs"] });
  };

  const addRecord = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeOrgId) return;
    await apiFetch(`/business/organizations/${activeOrgId}/records`, {
      method: "POST",
      body: JSON.stringify({ ...recForm, quantity_kg: Number(recForm.quantity_kg) }),
    });
    await qc.invalidateQueries({ queryKey: ["biz-records", activeOrgId] });
  };

  const downloadReport = async (fmt: "csv" | "pdf") => {
    if (!activeOrgId) return;
    const { access } = getStoredTokens();
    const res = await fetch(`/api/v1/business/organizations/${activeOrgId}/export/${fmt}`, {
      headers: access ? { Authorization: `Bearer ${access}` } : {},
    });
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `wastewise-org-report.${fmt}`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <PortalShell title="Business & Institution" subtitle="Apartments, Schools, Colleges, Offices & Restaurants">
      {!user ? (
        <div className="bg-white rounded-3xl p-8 border border-emerald-100 space-y-3">
          <h1 className="text-xl font-bold text-[#1B4332]">Sign In Required</h1>
          <p className="text-sm text-gray-600">Sign in (e.g., <code>business@wastewise.in</code>) to register your organization and export waste reports.</p>
          <Link to="/profile" className="inline-block bg-[#1B4332] text-white text-xs font-semibold px-4 py-2 rounded-xl">Sign In</Link>
        </div>
      ) : (
        <div className="space-y-6">
          <form onSubmit={createOrg} className="bg-white rounded-3xl p-5 border border-emerald-100 shadow-sm grid grid-cols-1 sm:grid-cols-5 gap-3 items-end">
            <div className="sm:col-span-2">
              <label className="block text-xs font-semibold text-gray-600 mb-1">Register Organization</label>
              <input value={orgForm.name} onChange={(e) => setOrgForm({ ...orgForm, name: e.target.value })} placeholder="Organization / Apartment Name" required className="w-full border border-emerald-200 rounded-xl px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-600 mb-1">Type</label>
              <select value={orgForm.org_type} onChange={(e) => setOrgForm({ ...orgForm, org_type: e.target.value })} className="w-full border border-emerald-200 rounded-xl px-3 py-2 text-sm bg-white">
                <option value="apartment">Apartment</option>
                <option value="school">School</option>
                <option value="college">College</option>
                <option value="office">Office</option>
                <option value="restaurant">Restaurant</option>
                <option value="commercial_building">Commercial Building</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-600 mb-1">City</label>
              <input value={orgForm.city} onChange={(e) => setOrgForm({ ...orgForm, city: e.target.value })} required className="w-full border border-emerald-200 rounded-xl px-3 py-2 text-sm" />
            </div>
            <button type="submit" className="inline-flex items-center justify-center gap-1 bg-[#1B4332] text-white font-semibold py-2 px-4 rounded-xl text-sm">
              <Plus className="w-4 h-4" /> Add Org
            </button>
          </form>

          {orgs.length > 0 && (
            <>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <select
                  value={activeOrgId}
                  onChange={(e) => setSelectedOrgId(e.target.value)}
                  className="border border-emerald-200 rounded-xl px-3.5 py-2 text-sm font-semibold bg-white"
                >
                  {orgs.map((o: any) => (
                    <option key={o.id} value={o.id}>{o.name} ({o.org_type})</option>
                  ))}
                </select>
                <div className="flex gap-2">
                  <button onClick={() => void downloadReport("csv")} className="inline-flex items-center gap-1.5 bg-[#ECFDF5] border border-emerald-200 text-[#1B4332] text-xs font-bold px-3.5 py-2 rounded-xl">
                    <Download className="w-4 h-4" /> Export CSV
                  </button>
                  <button onClick={() => void downloadReport("pdf")} className="inline-flex items-center gap-1.5 bg-[#1B4332] text-white text-xs font-bold px-3.5 py-2 rounded-xl">
                    <FileText className="w-4 h-4" /> Export PDF Report
                  </button>
                </div>
              </div>

              {recordsData?.summary && (
                <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                  <div className="bg-white rounded-2xl p-4 border border-emerald-100"><div className="text-xs text-gray-500">Total Recorded</div><div className="text-xl font-extrabold text-[#1B4332]">{recordsData.summary.total_generated_kg} kg</div></div>
                  <div className="bg-white rounded-2xl p-4 border border-emerald-100"><div className="text-xs text-gray-500">Recycled</div><div className="text-xl font-extrabold text-[#1B4332]">{recordsData.summary.total_recycled_kg} kg</div></div>
                  <div className="bg-white rounded-2xl p-4 border border-emerald-100"><div className="text-xs text-gray-500">Composted</div><div className="text-xl font-extrabold text-[#1B4332]">{recordsData.summary.total_composted_kg} kg</div></div>
                  <div className="bg-white rounded-2xl p-4 border border-emerald-100"><div className="text-xs text-gray-500">Segregation Compliance</div><div className="text-xl font-extrabold text-[#1B4332]">{recordsData.summary.compliance_rate_pct}%</div></div>
                </div>
              )}

              <form onSubmit={addRecord} className="bg-white rounded-3xl p-5 border border-emerald-100 shadow-sm grid grid-cols-1 sm:grid-cols-5 gap-3 items-end">
                <input type="date" value={recForm.recorded_date} onChange={(e) => setRecForm({ ...recForm, recorded_date: e.target.value })} className="border border-emerald-200 rounded-xl px-3 py-2 text-sm" />
                <select value={recForm.waste_category} onChange={(e) => setRecForm({ ...recForm, waste_category: e.target.value })} className="border border-emerald-200 rounded-xl px-3 py-2 text-sm bg-white">
                  <option value="wet_waste">Wet Waste</option>
                  <option value="dry_waste">Dry Waste</option>
                  <option value="e_waste">E-Waste</option>
                  <option value="hazardous_household">Hazardous</option>
                </select>
                <input type="number" step="0.5" value={recForm.quantity_kg} onChange={(e) => setRecForm({ ...recForm, quantity_kg: e.target.value })} placeholder="kg" className="border border-emerald-200 rounded-xl px-3 py-2 text-sm" />
                <select value={recForm.disposal_method} onChange={(e) => setRecForm({ ...recForm, disposal_method: e.target.value })} className="border border-emerald-200 rounded-xl px-3 py-2 text-sm bg-white">
                  <option value="composted">Composted</option>
                  <option value="recycled">Recycled</option>
                  <option value="municipal_collection">Municipal Collection</option>
                  <option value="e_waste_authorized">Authorized E-Waste</option>
                </select>
                <button type="submit" className="bg-[#2D6A4F] text-white font-semibold py-2 px-4 rounded-xl text-sm">Log Entry</button>
              </form>
            </>
          )}
        </div>
      )}
    </PortalShell>
  );
}

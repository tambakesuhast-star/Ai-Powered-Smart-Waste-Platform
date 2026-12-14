import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import PortalShell from "../../components/PortalShell";
import { apiFetch } from "../../lib/api";
import { useAuth } from "../../context/AuthContext";

export default function AdminPortalPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const isAdmin = user?.roles.includes("admin");
  const [docForm, setDocForm] = useState({
    title: "",
    publisher: "",
    applicable_region: "India",
    waste_category: "general",
    raw_text: "",
  });
  const [notice, setNotice] = useState<string | null>(null);

  const { data: users = [] } = useQuery({
    queryKey: ["admin-users", user?.id],
    queryFn: () => apiFetch<any[]>("/admin/users"),
    enabled: Boolean(isAdmin),
  });

  const { data: recyclers = [] } = useQuery({
    queryKey: ["admin-recyclers"],
    queryFn: () => apiFetch<any[]>("/marketplace/recyclers"),
    enabled: Boolean(isAdmin),
  });

  const { data: auditLogs = [] } = useQuery({
    queryKey: ["admin-audit-logs", user?.id],
    queryFn: () => apiFetch<any[]>("/admin/audit-logs"),
    enabled: Boolean(isAdmin),
  });

  const verifyRecycler = async (id: string, verified: boolean) => {
    await apiFetch(`/admin/recyclers/${id}/verify?verified=${verified}`, { method: "POST" });
    setNotice("Recycler verification status updated.");
    await qc.invalidateQueries({ queryKey: ["admin-recyclers"] });
  };

  const addKnowledge = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await apiFetch<any>("/admin/knowledge", {
      method: "POST",
      body: JSON.stringify(docForm),
    });
    setDocForm({ title: "", publisher: "", applicable_region: "India", waste_category: "general", raw_text: "" });
    setNotice(`Knowledge document indexed (${res.chunks_indexed} RAG chunks).`);
  };

  return (
    <PortalShell title="Admin Console" subtitle="RBAC Governance, Verification, RAG Knowledge & Audit Logs">
      {!isAdmin ? (
        <div className="bg-white rounded-3xl p-8 border border-emerald-100 space-y-3">
          <h1 className="text-xl font-bold text-[#1B4332]">Administrator Access Required</h1>
          <p className="text-sm text-gray-600">Sign in with <code>admin@wastewise.in</code> on the Profile page to access platform administration.</p>
          <Link to="/profile" className="inline-block bg-[#1B4332] text-white text-xs font-semibold px-4 py-2 rounded-xl">Sign In</Link>
        </div>
      ) : (
        <div className="space-y-6">
          {notice && <div className="bg-emerald-50 border border-emerald-200 text-emerald-900 text-xs p-3 rounded-xl">{notice}</div>}

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Users */}
            <div className="bg-white rounded-3xl p-5 border border-emerald-100 shadow-sm space-y-3">
              <h2 className="font-bold text-[#1B4332]">Registered Users ({users.length})</h2>
              <div className="max-h-60 overflow-y-auto space-y-2">
                {users.map((u: any) => (
                  <div key={u.id} className="text-xs p-3 rounded-xl bg-[#F9FBF9] border border-emerald-100 flex justify-between">
                    <div>
                      <div className="font-bold">{u.full_name}</div>
                      <div className="text-gray-500">{u.email}</div>
                    </div>
                    <span className="font-semibold text-[#2D6A4F]">{u.roles.join(", ")}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Recycler Verification */}
            <div className="bg-white rounded-3xl p-5 border border-emerald-100 shadow-sm space-y-3">
              <h2 className="font-bold text-[#1B4332]">Recycler Verification Queue</h2>
              {recyclers.map((r: any) => (
                <div key={r.id} className="text-xs p-3 rounded-xl bg-[#F9FBF9] border border-emerald-100 flex items-center justify-between gap-2">
                  <div>
                    <div className="font-bold">{r.business_name}</div>
                    <div className="text-gray-500">{r.city} • {r.is_verified ? "Verified" : "Pending"}</div>
                  </div>
                  <button
                    onClick={() => void verifyRecycler(r.id, !r.is_verified)}
                    className="bg-[#1B4332] text-white px-3 py-1.5 rounded-lg font-semibold"
                  >
                    {r.is_verified ? "Revoke" : "Approve Badge"}
                  </button>
                </div>
              ))}
            </div>
          </div>

          {/* Add RAG Knowledge Document */}
          <form onSubmit={addKnowledge} className="bg-white rounded-3xl p-6 border border-emerald-100 shadow-sm space-y-3">
            <h2 className="font-bold text-[#1B4332]">Add Verified AI Knowledge Document (RAG)</h2>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <input value={docForm.title} onChange={(e) => setDocForm({ ...docForm, title: e.target.value })} placeholder="Document Title" required className="border border-emerald-200 rounded-xl px-3 py-2 text-sm" />
              <input value={docForm.publisher} onChange={(e) => setDocForm({ ...docForm, publisher: e.target.value })} placeholder="Publisher (e.g., CPCB / BBMP)" required className="border border-emerald-200 rounded-xl px-3 py-2 text-sm" />
              <input value={docForm.applicable_region} onChange={(e) => setDocForm({ ...docForm, applicable_region: e.target.value })} placeholder="Region" required className="border border-emerald-200 rounded-xl px-3 py-2 text-sm" />
            </div>
            <textarea value={docForm.raw_text} onChange={(e) => setDocForm({ ...docForm, raw_text: e.target.value })} placeholder="Verified guidance text to chunk and embed..." required rows={3} className="w-full border border-emerald-200 rounded-xl px-3 py-2 text-sm" />
            <button type="submit" className="bg-[#1B4332] text-white font-semibold px-5 py-2.5 rounded-xl text-sm">
              Index into RAG Knowledge Store
            </button>
          </form>

          {/* Audit Logs */}
          <div className="bg-white rounded-3xl p-5 border border-emerald-100 shadow-sm space-y-3">
            <h2 className="font-bold text-[#1B4332]">Security & Audit Logs</h2>
            <div className="max-h-56 overflow-y-auto space-y-1.5">
              {auditLogs.map((l: any) => (
                <div key={l.id} className="text-xs p-2.5 rounded-lg bg-[#F9FBF9] border border-emerald-100 flex justify-between">
                  <span><strong>{l.action}</strong> on {l.resource_type} ({l.actor_role || "system"})</span>
                  <span className="text-gray-400">{new Date(l.created_at).toLocaleString()}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </PortalShell>
  );
}

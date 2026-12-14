import { useQuery } from "@tanstack/react-query";
import { Download, FileCheck2, Info, Recycle } from "lucide-react";
import { Link } from "react-router-dom";
import { apiFetch, getStoredTokens } from "../lib/api";
import { useAuth } from "../context/AuthContext";

export default function ActivityPage() {
  const { user } = useAuth();

  const { data: dashboard } = useQuery({
    queryKey: ["user-dashboard", user?.id],
    queryFn: () => apiFetch<any>("/users/dashboard"),
    enabled: Boolean(user),
  });

  const { data: reports = [] } = useQuery({
    queryKey: ["my-waste-reports", user?.id],
    queryFn: () => apiFetch<any[]>("/reports"),
    enabled: Boolean(user),
  });

  const downloadCsv = async () => {
    const { access } = getStoredTokens();
    const res = await fetch("/api/v1/users/activity/export", {
      headers: access ? { Authorization: `Bearer ${access}` } : {},
    });
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "wastewise-activity-history.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  if (!user) {
    return (
      <div className="bg-white rounded-3xl p-8 border border-emerald-100 text-center space-y-4">
        <h1 className="text-2xl font-extrabold text-[#1B4332]">My Activity Dashboard</h1>
        <p className="text-sm text-gray-600">Sign in to view your scanned items, pickup history, quiz scores, and downloadable reports.</p>
        <Link to="/profile" className="inline-block bg-[#1B4332] text-white font-semibold px-6 py-3 rounded-xl text-sm">
          Sign In
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-[#1B4332]">
            Welcome back, {dashboard?.welcome_name || user.full_name}
          </h1>
          <p className="text-sm text-gray-600 mt-1">Your verified waste scans, collections, learning progress, and reports.</p>
        </div>
        <button
          onClick={() => void downloadCsv()}
          className="inline-flex items-center gap-2 bg-[#1B4332] hover:bg-[#2D6A4F] text-white font-semibold px-4 py-2.5 rounded-xl text-sm"
        >
          <Download className="w-4 h-4" /> Download Activity CSV
        </button>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Waste Items Scanned", value: dashboard?.total_items_scanned ?? 0 },
          { label: "Pending Pickups", value: dashboard?.pending_pickups ?? 0 },
          { label: "Completed Pickups", value: dashboard?.completed_pickups ?? 0 },
          { label: "Diverted (Recorded kg)", value: `${dashboard?.recorded_material_diverted_kg ?? 0} kg` },
        ].map((stat, idx) => (
          <div key={idx} className="bg-white rounded-2xl p-5 border border-emerald-100 shadow-sm">
            <div className="text-xs font-semibold text-gray-500">{stat.label}</div>
            <div className="text-2xl font-extrabold text-[#1B4332] mt-1">{stat.value}</div>
          </div>
        ))}
      </div>

      <div className="bg-[#ECFDF5] border border-emerald-200 rounded-2xl p-4 text-xs text-[#1B4332] flex items-start gap-2">
        <Info className="w-4 h-4 shrink-0 mt-0.5" />
        <span>{dashboard?.impact_methodology_note}</span>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-3xl p-6 border border-emerald-100 shadow-sm space-y-3">
          <h2 className="font-bold text-[#1B4332] flex items-center gap-2">
            <Recycle className="w-4 h-4 text-[#2D6A4F]" /> Recent Activity & Learning
          </h2>
          <div className="text-xs text-gray-600 bg-[#F9FBF9] p-3 rounded-xl border border-emerald-100">
            Quizzes completed: <strong>{dashboard?.learning_progress?.quizzes_completed ?? 0}</strong> • Avg score:{" "}
            <strong>{dashboard?.learning_progress?.average_score_pct ?? 0}%</strong> • Events joined:{" "}
            <strong>{dashboard?.community_events_joined ?? 0}</strong>
          </div>
          {(dashboard?.recent_activity || []).map((a: any, idx: number) => (
            <div key={idx} className="p-3 rounded-xl bg-[#F9FBF9] border border-emerald-100 text-xs flex justify-between gap-2">
              <span className="font-medium text-[#1F2937]">{a.summary}</span>
              <span className="text-gray-400 shrink-0">{new Date(a.created_at).toLocaleDateString()}</span>
            </div>
          ))}
        </div>

        <div className="bg-white rounded-3xl p-6 border border-emerald-100 shadow-sm space-y-3">
          <h2 className="font-bold text-[#1B4332] flex items-center gap-2">
            <FileCheck2 className="w-4 h-4 text-[#2D6A4F]" /> My Smart Waste Issue Reports
          </h2>
          {reports.map((r: any) => (
            <div key={r.id} className="p-3.5 rounded-xl bg-[#F9FBF9] border border-emerald-100 space-y-1">
              <div className="flex items-center justify-between">
                <span className="font-bold text-xs text-[#1B4332]">{r.tracking_id} • {r.category}</span>
                <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-emerald-100 text-[#1B4332]">{r.status}</span>
              </div>
              <div className="text-xs text-gray-700">{r.description}</div>
              <div className="text-[11px] text-gray-500">
                {r.city} • Municipal portal synced: {r.municipal_integration_confirmed ? "Yes" : "Local queue only"}
              </div>
            </div>
          ))}
          {reports.length === 0 && <p className="text-sm text-gray-500">No waste issue reports submitted yet.</p>}
        </div>
      </div>
    </div>
  );
}

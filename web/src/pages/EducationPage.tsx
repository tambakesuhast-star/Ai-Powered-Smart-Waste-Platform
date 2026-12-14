import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { BookOpen, CheckCircle2, Clock } from "lucide-react";
import { apiFetch, cacheOfflineData, readOfflineData } from "../lib/api";

export default function EducationPage() {
  const [audience, setAudience] = useState<string>("");

  const { data: articles = [] } = useQuery({
    queryKey: ["education-articles", audience],
    queryFn: async () => {
      try {
        const res = await apiFetch<any[]>(
          `/education/articles${audience ? `?audience=${encodeURIComponent(audience)}` : ""}`
        );
        cacheOfflineData(`edu_${audience || "all"}`, res);
        return res;
      } catch {
        return readOfflineData<any[]>(`edu_${audience || "all"}`) || [];
      }
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-[#1B4332]">Environmental Education</h1>
          <p className="text-sm text-gray-600 mt-1">
            Practical lessons on Reduce-Reuse-Recycle, home composting, e-waste, and circular living (offline cached).
          </p>
        </div>
        <select
          value={audience}
          onChange={(e) => setAudience(e.target.value)}
          className="border border-emerald-200 rounded-xl px-3.5 py-2 text-sm bg-white"
        >
          <option value="">All Audiences</option>
          <option value="all">Households & Adults</option>
          <option value="kids">Kids & Students</option>
        </select>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {articles.map((a: any) => (
          <article key={a.id} className="bg-white rounded-3xl p-6 border border-emerald-100 shadow-sm space-y-3">
            <div className="flex items-center justify-between text-xs">
              <span className="font-bold uppercase text-[#2D6A4F] bg-[#ECFDF5] px-2.5 py-1 rounded-full">
                {a.topic}
              </span>
              <span className="inline-flex items-center gap-1 text-gray-500">
                <Clock className="w-3.5 h-3.5" /> {a.reading_minutes} min • {a.audience}
              </span>
            </div>
            <h2 className="text-lg font-extrabold text-[#1B4332] flex items-start gap-2">
              <BookOpen className="w-5 h-5 text-[#2D6A4F] shrink-0 mt-0.5" />
              <span>{a.title}</span>
            </h2>
            <p className="text-sm text-gray-600">{a.summary}</p>
            <div className="text-sm text-gray-700 whitespace-pre-wrap bg-[#F9FBF9] p-4 rounded-2xl border border-emerald-100">
              {a.content_markdown}
            </div>
            {a.practical_steps?.length > 0 && (
              <div>
                <div className="text-xs font-bold text-[#1B4332] mb-1">Practical Action Checklist:</div>
                <ul className="space-y-1">
                  {a.practical_steps.map((s: string, i: number) => (
                    <li key={i} className="text-xs text-gray-700 flex items-center gap-1.5">
                      <CheckCircle2 className="w-3.5 h-3.5 text-[#2D6A4F] shrink-0" />
                      <span>{s}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
            <div className="text-[11px] text-gray-400">{a.source_reference}</div>
          </article>
        ))}
      </div>
    </div>
  );
}

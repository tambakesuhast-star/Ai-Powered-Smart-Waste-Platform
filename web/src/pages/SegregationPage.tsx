import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Award, CheckCircle2, HelpCircle, XCircle } from "lucide-react";
import { apiFetch, cacheOfflineData, readOfflineData } from "../lib/api";

export default function SegregationPage() {
  const [selectedAnswers, setSelectedAnswers] = useState<Record<string, number>>({});
  const [quizResult, setQuizResult] = useState<any | null>(null);

  const { data: guide = [] } = useQuery({
    queryKey: ["segregation-guide"],
    queryFn: async () => {
      try {
        const res = await apiFetch<any[]>("/waste/segregation");
        cacheOfflineData("segregation_guide", res);
        return res;
      } catch {
        return readOfflineData<any[]>("segregation_guide") || [];
      }
    },
  });

  const { data: quizzes = [] } = useQuery({
    queryKey: ["segregation-quizzes"],
    queryFn: () => apiFetch<any[]>("/education/quizzes"),
  });

  const activeQuiz = quizzes[0];

  useEffect(() => {
    setQuizResult(null);
    setSelectedAnswers({});
  }, [activeQuiz?.id]);

  const submitQuiz = async () => {
    if (!activeQuiz) return;
    const res = await apiFetch<any>(`/education/quizzes/${activeQuiz.id}/submit`, {
      method: "POST",
      body: JSON.stringify({ answers: selectedAnswers }),
    });
    setQuizResult(res);
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-[#1B4332]">Smart Waste Segregation Guide</h1>
        <p className="text-sm text-gray-600 mt-1">
          Practical instructions aligned with India&apos;s Solid Waste Management Rules, 2016 (cached automatically for offline viewing).
        </p>
      </div>

      {/* Category Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {guide.map((entry: any) => {
          const { category, rules } = entry;
          const rule = rules?.[0];
          return (
            <div key={category.id} className="bg-white rounded-3xl p-6 border border-emerald-100 shadow-sm space-y-3">
              <div className="flex items-center justify-between gap-2">
                <h2 className="text-lg font-extrabold text-[#1B4332]">{category.name}</h2>
                <span
                  className="text-xs font-bold text-white px-3 py-1 rounded-full"
                  style={{ backgroundColor: category.bin_color }}
                >
                  {category.bin_label}
                </span>
              </div>
              <p className="text-sm text-gray-700">{category.description}</p>

              <div>
                <div className="text-xs font-bold uppercase text-[#2D6A4F]">Examples</div>
                <div className="flex flex-wrap gap-1.5 mt-1">
                  {category.examples.map((ex: string, i: number) => (
                    <span key={i} className="text-xs bg-[#ECFDF5] text-[#1B4332] px-2.5 py-0.5 rounded-full">
                      {ex}
                    </span>
                  ))}
                </div>
              </div>

              {rule && (
                <>
                  <div className="text-sm text-gray-700 bg-[#F9FBF9] p-3 rounded-xl border border-emerald-100">
                    <strong>How to Segregate:</strong> {rule.segregation_method}
                  </div>
                  <div>
                    <div className="text-xs font-bold text-[#1B4332]">Preparation Steps:</div>
                    <ul className="list-disc pl-5 text-xs text-gray-700 mt-1 space-y-1">
                      {rule.preparation_steps.map((s: string, i: number) => (
                        <li key={i}>{s}</li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <div className="text-xs font-bold text-red-700">Avoid:</div>
                    <ul className="list-disc pl-5 text-xs text-gray-700 mt-1 space-y-1">
                      {rule.avoid_actions.map((a: string, i: number) => (
                        <li key={i}>{a}</li>
                      ))}
                    </ul>
                  </div>
                  <div className="text-[11px] text-gray-500 pt-1">
                    <strong>Treatment:</strong> {rule.treatment_options} • <em>{rule.source_reference}</em>
                  </div>
                </>
              )}
            </div>
          );
        })}
      </div>

      {/* Interactive Segregation Quiz */}
      {activeQuiz && (
        <section className="bg-white rounded-3xl p-6 sm:p-8 border border-emerald-200 shadow-sm space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <span className="inline-flex items-center gap-1.5 text-xs font-bold text-[#2D6A4F] bg-[#ECFDF5] px-3 py-1 rounded-full">
                <HelpCircle className="w-3.5 h-3.5" /> Interactive Quiz • {activeQuiz.difficulty}
              </span>
              <h2 className="text-xl font-extrabold text-[#1B4332] mt-2">{activeQuiz.title}</h2>
              <p className="text-sm text-gray-600">{activeQuiz.description}</p>
            </div>
            {quizResult && (
              <div className="flex items-center gap-2 bg-[#1B4332] text-white px-4 py-2.5 rounded-2xl">
                <Award className="w-5 h-5 text-[#A3E635]" />
                <span className="font-bold">
                  Score: {quizResult.score} / {quizResult.total_questions} ({quizResult.percentage}%)
                </span>
              </div>
            )}
          </div>

          <div className="space-y-4">
            {activeQuiz.questions.map((q: any, idx: number) => {
              const fb = quizResult?.breakdown?.find((b: any) => b.question_id === q.id);
              return (
                <div key={q.id} className="p-4 rounded-2xl bg-[#F9FBF9] border border-emerald-100 space-y-2.5">
                  <div className="font-semibold text-sm text-[#1F2937]">
                    {idx + 1}. {q.prompt}
                  </div>
                  {q.image_hint && (
                    <div className="text-xs text-[#2D6A4F] italic">Visual item cue: {q.image_hint}</div>
                  )}
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    {q.options.map((opt: string, optIdx: number) => {
                      const selected = selectedAnswers[q.id] === optIdx;
                      return (
                        <button
                          key={optIdx}
                          type="button"
                          onClick={() => setSelectedAnswers((prev) => ({ ...prev, [q.id]: optIdx }))}
                          className={`text-left text-xs sm:text-sm px-3.5 py-2.5 rounded-xl border transition-colors ${
                            selected
                              ? "bg-[#1B4332] text-white border-[#1B4332]"
                              : "bg-white hover:bg-emerald-50 border-emerald-200 text-[#1F2937]"
                          }`}
                        >
                          {opt}
                        </button>
                      );
                    })}
                  </div>
                  {fb && (
                    <div
                      className={`text-xs p-3 rounded-xl flex items-start gap-2 ${
                        fb.is_correct ? "bg-emerald-100 text-emerald-900" : "bg-red-50 text-red-800"
                      }`}
                    >
                      {fb.is_correct ? <CheckCircle2 className="w-4 h-4 shrink-0" /> : <XCircle className="w-4 h-4 shrink-0" />}
                      <div>
                        <strong>{fb.is_correct ? "Correct!" : "Review:"}</strong> {fb.explanation}
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          <button
            onClick={submitQuiz}
            disabled={Object.keys(selectedAnswers).length === 0}
            className="bg-[#1B4332] hover:bg-[#2D6A4F] text-white font-bold px-6 py-3 rounded-2xl disabled:opacity-50"
          >
            Check My Answers
          </button>
        </section>
      )}
    </div>
  );
}

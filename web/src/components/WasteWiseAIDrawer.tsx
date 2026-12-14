import React, { useRef, useState } from "react";
import { Bot, Mic, MicOff, Pause, Send, Volume2, X } from "lucide-react";
import { apiFetch } from "../lib/api";
import { useLanguage } from "../context/LanguageContext";
import { useAuth } from "../context/AuthContext";

interface ChatTurn {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: Array<{ document_title: string; publisher: string; applicable_region: string }>;
  followUps?: string[];
  inferenceMode?: string;
}

function renderFormattedText(text: string) {
  return text.split("\n").map((line, lineIdx) => {
    const parts = line.split(/(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/g);
    return (
      <div key={lineIdx} className={line.trim() === "" ? "h-2" : undefined}>
        {parts.map((part, i) => {
          if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
            return <strong key={i}>{part.slice(2, -2)}</strong>;
          }
          if (part.startsWith("*") && part.endsWith("*") && part.length > 2) {
            return <em key={i}>{part.slice(1, -1)}</em>;
          }
          if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {
            return (
              <code key={i} className="bg-emerald-50 text-[#1B4332] px-1 py-0.5 rounded text-xs">
                {part.slice(1, -1)}
              </code>
            );
          }
          return <React.Fragment key={i}>{part}</React.Fragment>;
        })}
      </div>
    );
  });
}

export default function WasteWiseAIDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { lang, tr, speechLocale } = useLanguage();
  const { user } = useAuth();
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [listening, setListening] = useState(false);
  const [speakingId, setSpeakingId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatTurn[]>([
    {
      id: "welcome",
      role: "assistant",
      content:
        "Hello! I am WasteWise AI. Ask me how to segregate kitchen waste, recycle plastics or e-waste, handle batteries safely, or reduce apartment waste.",
      followUps: [
        "Where should I throw a plastic bottle?",
        "How should I dispose of batteries?",
        "How do I compost kitchen waste?",
      ],
    },
  ]);

  const recognitionRef = useRef<any>(null);

  if (!open) return null;

  const speechSupported =
    typeof window !== "undefined" &&
    ("SpeechRecognition" in window || "webkitSpeechRecognition" in window);

  const ttsSupported = typeof window !== "undefined" && "speechSynthesis" in window;

  const sendMessage = async (textOverride?: string) => {
    const q = (textOverride ?? input).trim();
    if (!q || loading) return;
    setInput("");
    const userTurn: ChatTurn = { id: `u-${Date.now()}`, role: "user", content: q };
    setMessages((prev) => [...prev, userTurn]);
    setLoading(true);
    try {
      const res = await apiFetch<any>("/ai/chat", {
        method: "POST",
        body: JSON.stringify({
          message: q,
          session_id: sessionId,
          language: lang,
          city: user?.profile?.city || undefined,
        }),
      });
      setSessionId(res.session_id);
      setMessages((prev) => [
        ...prev,
        {
          id: res.message_id || `a-${Date.now()}`,
          role: "assistant",
          content: res.reply,
          sources: res.sources,
          followUps: res.follow_up_questions,
          inferenceMode: res.inference_mode,
        },
      ]);
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          role: "assistant",
          content: `Unable to reach WasteWise AI right now: ${err.message}`,
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const toggleVoiceInput = () => {
    if (!speechSupported) return;
    if (listening && recognitionRef.current) {
      recognitionRef.current.stop();
      setListening(false);
      return;
    }
    const SpeechRec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    const rec = new SpeechRec();
    rec.lang = speechLocale;
    rec.interimResults = false;
    rec.onresult = (e: any) => {
      const transcript = e.results?.[0]?.[0]?.transcript || "";
      if (transcript) setInput(transcript);
      setListening(false);
    };
    rec.onerror = () => setListening(false);
    rec.onend = () => setListening(false);
    recognitionRef.current = rec;
    setListening(true);
    rec.start();
  };

  const toggleSpeak = (id: string, text: string) => {
    if (!ttsSupported) return;
    if (speakingId === id) {
      window.speechSynthesis.cancel();
      setSpeakingId(null);
      return;
    }
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text.replace(/[*#`]/g, ""));
    utter.lang = speechLocale;
    utter.onend = () => setSpeakingId(null);
    setSpeakingId(id);
    window.speechSynthesis.speak(utter);
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end">
      <div className="fixed inset-0 bg-black/40" onClick={onClose} />
      <div className="relative z-10 w-full max-w-md bg-white h-full flex flex-col shadow-2xl">
        <div className="bg-[#1B4332] text-white px-5 py-4 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <Bot className="w-6 h-6 text-[#A3E635]" />
            <div>
              <h2 className="font-bold text-base">{tr("aiAssistantTitle")}</h2>
              <p className="text-xs text-emerald-200">RAG-Grounded & Multilingual Assistant</p>
            </div>
          </div>
          <button onClick={onClose} className="p-1.5 rounded-lg hover:bg-white/10" aria-label="Close AI Assistant">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-[#F9FBF9]">
          {messages.map((m) => (
            <div key={m.id} className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}>
              <div
                className={`max-w-[90%] rounded-2xl px-4 py-3 text-sm whitespace-pre-wrap leading-relaxed ${
                  m.role === "user"
                    ? "bg-[#1B4332] text-white"
                    : "bg-white border border-emerald-100 text-[#1F2937] shadow-sm"
                }`}
              >
                {m.role === "assistant" ? renderFormattedText(m.content) : m.content}
                {m.role === "assistant" && m.sources && m.sources.length > 0 && (
                  <div className="mt-3 pt-2 border-t border-emerald-100 text-xs text-emerald-800 space-y-1">
                    <div className="font-semibold">Grounded Sources:</div>
                    {m.sources.map((s, idx) => (
                      <div key={idx}>• {s.document_title} ({s.publisher})</div>
                    ))}
                  </div>
                )}
                {m.role === "assistant" && ttsSupported && (
                  <div className="mt-2 flex items-center justify-between gap-2">
                    <button
                      onClick={() => toggleSpeak(m.id, m.content)}
                      className="inline-flex items-center gap-1 text-xs text-[#2D6A4F] hover:underline font-medium"
                    >
                      {speakingId === m.id ? <Pause className="w-3.5 h-3.5" /> : <Volume2 className="w-3.5 h-3.5" />}
                      {speakingId === m.id ? "Pause narration" : "Listen"}
                    </button>
                    {m.inferenceMode && (
                      <span className="text-[10px] text-gray-400">mode: {m.inferenceMode}</span>
                    )}
                  </div>
                )}
              </div>
              {m.role === "assistant" && m.followUps && m.followUps.length > 0 && (
                <div className="flex flex-wrap gap-1.5 mt-2">
                  {m.followUps.map((f, idx) => (
                    <button
                      key={idx}
                      onClick={() => void sendMessage(f)}
                      className="text-xs bg-[#ECFDF5] hover:bg-emerald-100 text-[#1B4332] border border-emerald-200 rounded-full px-3 py-1"
                    >
                      {f}
                    </button>
                  ))}
                </div>
              )}
            </div>
          ))}
          {loading && <div className="text-xs text-gray-500 italic">Thinking with WasteWise knowledge base...</div>}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            void sendMessage();
          }}
          className="p-3 bg-white border-t border-emerald-100 flex items-center gap-2"
        >
          {speechSupported && (
            <button
              type="button"
              onClick={toggleVoiceInput}
              className={`p-2.5 rounded-xl border ${
                listening
                  ? "bg-red-50 border-red-300 text-red-600 animate-pulse"
                  : "border-emerald-200 text-[#1B4332] hover:bg-emerald-50"
              }`}
              title={listening ? "Stop recording" : "Speak query"}
            >
              {listening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
            </button>
          )}
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={tr("askPlaceholder")}
            className="flex-1 text-sm border border-emerald-200 rounded-xl px-3.5 py-2.5 focus:outline-none focus:ring-2 focus:ring-[#2D6A4F]"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="p-2.5 rounded-xl bg-[#1B4332] hover:bg-[#2D6A4F] text-white disabled:opacity-50"
            aria-label="Send message"
          >
            <Send className="w-4 h-4" />
          </button>
        </form>
      </div>
    </div>
  );
}

import React, { useRef, useState } from "react";
import { AlertTriangle, Camera, CheckCircle2, MapPin, RefreshCw, Upload } from "lucide-react";
import { apiFetch } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";

const CATEGORY_OPTIONS = [
  { slug: "wet_waste", label: "Wet Waste (Green Bin)" },
  { slug: "dry_waste", label: "Dry Waste (Blue Bin)" },
  { slug: "hazardous_household", label: "Hazardous Household Waste" },
  { slug: "e_waste", label: "Electronic Waste (E-Waste)" },
  { slug: "sanitary_waste", label: "Sanitary Waste (Red/Wrapped)" },
  { slug: "special_waste", label: "Other & Special Waste" },
];

export default function ScannerPage() {
  const { user } = useAuth();
  const { lang } = useLanguage();
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);

  const [cameraActive, setCameraActive] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [itemHint, setItemHint] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<any | null>(null);
  const [correctedCat, setCorrectedCat] = useState<string>("");
  const [feedbackSent, setFeedbackSent] = useState(false);

  const startCamera = async () => {
    setError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
      streamRef.current = stream;
      setCameraActive(true);
      setTimeout(() => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          void videoRef.current.play();
        }
      }, 100);
    } catch {
      setError("Camera access was denied or unavailable. Please upload a photo from your gallery instead.");
    }
  };

  const stopCamera = () => {
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    setCameraActive(false);
  };

  const capturePhoto = () => {
    if (!videoRef.current) return;
    const canvas = document.createElement("canvas");
    canvas.width = videoRef.current.videoWidth || 640;
    canvas.height = videoRef.current.videoHeight || 480;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(videoRef.current, 0, 0, canvas.width, canvas.height);
    canvas.toBlob((blob) => {
      if (blob) {
        const file = new File([blob], `camera-capture-${Date.now()}.jpg`, { type: "image/jpeg" });
        setSelectedFile(file);
        setPreviewUrl(URL.createObjectURL(file));
        stopCamera();
      }
    }, "image/jpeg", 0.9);
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (!f) return;
    setSelectedFile(f);
    setPreviewUrl(URL.createObjectURL(f));
    setResult(null);
    setFeedbackSent(false);
  };

  const handleAnalyze = async () => {
    if (!selectedFile) return;
    setLoading(true);
    setError(null);
    setFeedbackSent(false);
    try {
      const fd = new FormData();
      fd.append("file", selectedFile);
      fd.append("language", lang);
      if (user?.profile?.city) fd.append("city", user.profile.city);
      if (itemHint.trim()) fd.append("item_hint", itemHint.trim());

      const data = await apiFetch<any>("/waste/scan", { method: "POST", body: fd });
      setResult(data);
      if (data.items?.[0]?.category_slug) {
        setCorrectedCat(data.items[0].category_slug);
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const submitFeedback = async (accurate: boolean, itemId: string) => {
    if (!result) return;
    await apiFetch(`/waste/scan/${result.scan_id}/feedback`, {
      method: "POST",
      body: JSON.stringify({
        scan_item_id: itemId,
        is_accurate: accurate,
        corrected_category_slug: accurate ? undefined : correctedCat,
      }),
    });
    setFeedbackSent(true);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-[#1B4332]">AI Waste Scanner</h1>
        <p className="text-sm text-gray-600 mt-1">
          Capture or upload a waste item to classify its bin, recycling potential, and safe preparation steps.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Capture / Upload Panel */}
        <div className="bg-white rounded-3xl p-6 border border-emerald-100 shadow-sm space-y-4">
          <div className="flex flex-wrap gap-3">
            <button
              onClick={cameraActive ? stopCamera : startCamera}
              className="inline-flex items-center gap-2 bg-[#1B4332] hover:bg-[#2D6A4F] text-white font-semibold px-4 py-2.5 rounded-xl text-sm"
            >
              <Camera className="w-4 h-4" />
              {cameraActive ? "Stop Camera" : "Open Camera"}
            </button>
            <label className="inline-flex items-center gap-2 bg-[#ECFDF5] hover:bg-emerald-100 text-[#1B4332] border border-emerald-200 font-semibold px-4 py-2.5 rounded-xl text-sm cursor-pointer">
              <Upload className="w-4 h-4" />
              Upload from Gallery
              <input type="file" accept="image/jpeg,image/png,image/webp" onChange={handleFileSelect} className="hidden" />
            </label>
          </div>

          {cameraActive && (
            <div className="space-y-3">
              <video ref={videoRef} className="w-full rounded-2xl bg-black max-h-72 object-cover" playsInline muted />
              <button
                onClick={capturePhoto}
                className="w-full bg-[#84CC16] hover:bg-[#a3e635] text-[#1B4332] font-bold py-3 rounded-xl"
              >
                Capture Photo
              </button>
            </div>
          )}

          {!cameraActive && previewUrl && (
            <img src={previewUrl} alt="Selected waste item" className="w-full max-h-72 object-contain rounded-2xl bg-[#F9FBF9] border border-emerald-100" />
          )}

          {!cameraActive && !previewUrl && (
            <div className="border-2 border-dashed border-emerald-200 rounded-2xl p-10 text-center text-gray-500 text-sm">
              Select an image or open your camera to begin scanning.
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">
              Optional Item Description (helps confirm ambiguous objects)
            </label>
            <input
              value={itemHint}
              onChange={(e) => setItemHint(e.target.value)}
              placeholder="e.g., plastic water bottle, AA battery, banana peel, mobile charger"
              className="w-full border border-emerald-200 rounded-xl px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#2D6A4F]"
            />
          </div>

          <button
            onClick={handleAnalyze}
            disabled={!selectedFile || loading}
            className="w-full bg-[#1B4332] hover:bg-[#2D6A4F] text-white font-bold py-3.5 rounded-2xl disabled:opacity-50 flex items-center justify-center gap-2"
          >
            {loading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Camera className="w-4 h-4" />}
            {loading ? "Analyzing Image..." : "Analyze Waste Item"}
          </button>

          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 text-sm rounded-xl p-3">{error}</div>
          )}
        </div>

        {/* Results Panel */}
        <div className="space-y-4">
          {!result ? (
            <div className="bg-white rounded-3xl p-8 border border-emerald-100 text-center text-gray-500 text-sm">
              Classification results, confidence level, preparation steps, and suitable nearby facilities will appear here.
            </div>
          ) : (
            <div className="bg-white rounded-3xl p-6 border border-emerald-100 shadow-sm space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-[#2D6A4F]">
                  Analysis Result ({result.inference_mode})
                </span>
                {result.low_confidence_warning && (
                  <span className="inline-flex items-center gap-1 text-xs bg-amber-100 text-amber-800 px-2.5 py-1 rounded-full font-semibold">
                    <AlertTriangle className="w-3.5 h-3.5" /> Low Confidence — Verify Below
                  </span>
                )}
              </div>

              <p className="text-xs text-gray-600 bg-[#F9FBF9] p-3 rounded-xl border border-emerald-100">
                {result.safety_notice}
              </p>

              {result.items.map((item: any) => (
                <div key={item.id} className="p-4 rounded-2xl bg-[#ECFDF5] border border-emerald-200 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <div className="text-lg font-extrabold text-[#1B4332]">{item.detected_object}</div>
                      <div className="text-xs text-gray-700">
                        Category: <strong>{item.category_slug}</strong> • Confidence:{" "}
                        <strong>{Math.round(item.confidence * 100)}%</strong>
                      </div>
                    </div>
                    <span className="px-3 py-1 rounded-full text-xs font-bold bg-[#1B4332] text-white">
                      {item.suggested_bin}
                    </span>
                  </div>

                  <div className="text-xs font-semibold text-[#1B4332]">
                    Recyclable: {item.recyclable ? "Yes (keep clean & dry)" : "No / Special handling required"}
                  </div>

                  <div>
                    <div className="text-xs font-bold text-[#1B4332] mb-1">Preparation Instructions:</div>
                    <ul className="list-disc pl-5 text-sm text-gray-700 space-y-1">
                      {item.preparation_instructions.map((step: string, idx: number) => (
                        <li key={idx}>{step}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="text-xs bg-white/80 p-3 rounded-xl border border-emerald-100 text-gray-700">
                    <strong>Precautions:</strong> {item.disposal_precautions}
                  </div>

                  {item.environmental_note && (
                    <div className="text-xs text-emerald-900 italic">{item.environmental_note}</div>
                  )}

                  {/* User Correction / Feedback */}
                  <div className="pt-2 border-t border-emerald-200 space-y-2">
                    <div className="text-xs font-semibold text-[#1B4332]">Was this classification accurate?</div>
                    {feedbackSent ? (
                      <div className="inline-flex items-center gap-1.5 text-xs text-emerald-800 font-semibold">
                        <CheckCircle2 className="w-4 h-4" /> Thank you! Your feedback has been saved.
                      </div>
                    ) : (
                      <div className="flex flex-wrap items-center gap-2">
                        <button
                          onClick={() => void submitFeedback(true, item.id)}
                          className="text-xs bg-[#1B4332] text-white px-3 py-1.5 rounded-lg font-semibold"
                        >
                          Yes, Accurate
                        </button>
                        <select
                          value={correctedCat}
                          onChange={(e) => setCorrectedCat(e.target.value)}
                          className="text-xs border border-emerald-300 rounded-lg px-2 py-1.5 bg-white"
                        >
                          {CATEGORY_OPTIONS.map((opt) => (
                            <option key={opt.slug} value={opt.slug}>
                              {opt.label}
                            </option>
                          ))}
                        </select>
                        <button
                          onClick={() => void submitFeedback(false, item.id)}
                          className="text-xs bg-white border border-emerald-300 text-[#1B4332] px-3 py-1.5 rounded-lg font-semibold"
                        >
                          Submit Correction
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              ))}

              {result.nearby_suitable_facilities?.length > 0 && (
                <div>
                  <div className="text-sm font-bold text-[#1B4332] mb-2 flex items-center gap-1.5">
                    <MapPin className="w-4 h-4" /> Suitable Facilities in Database
                  </div>
                  <div className="space-y-2">
                    {result.nearby_suitable_facilities.map((f: any) => (
                      <div key={f.id} className="text-xs p-3 rounded-xl bg-[#F9FBF9] border border-emerald-100">
                        <div className="font-semibold text-[#1F2937]">{f.name}</div>
                        <div className="text-gray-600">{f.address}</div>
                        <div className="text-gray-500 mt-0.5">
                          Status: {f.verification_status} • {f.source}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

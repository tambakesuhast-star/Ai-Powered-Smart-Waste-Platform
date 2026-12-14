import { useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import L from "leaflet";
import { Flag, LocateFixed, MapPin, Navigation, Search } from "lucide-react";
import { apiFetch, cacheOfflineData, readOfflineData } from "../lib/api";

export default function RecyclingMapPage() {
  const [city, setCity] = useState("");
  const [pinCode, setPinCode] = useState("");
  const [category, setCategory] = useState("");
  const [coords, setCoords] = useState<{ lat: number; lng: number } | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [reportText, setReportText] = useState("");
  const [reportNotice, setReportNotice] = useState<string | null>(null);

  const mapContainerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<L.Map | null>(null);
  const markersLayerRef = useRef<L.LayerGroup | null>(null);

  const params = new URLSearchParams();
  if (city.trim()) params.set("city", city.trim());
  if (pinCode.trim()) params.set("pin_code", pinCode.trim());
  if (category) params.set("category", category);
  if (coords) {
    params.set("lat", String(coords.lat));
    params.set("lng", String(coords.lng));
    params.set("radius_km", "50");
  }

  const { data: facilities = [] } = useQuery({
    queryKey: ["facilities", city, pinCode, category, coords],
    queryFn: async () => {
      try {
        const res = await apiFetch<any[]>(`/facilities?${params.toString()}`);
        cacheOfflineData("facilities_last", res);
        return res;
      } catch {
        return readOfflineData<any[]>("facilities_last") || [];
      }
    },
  });

  useEffect(() => {
    if (!mapContainerRef.current || mapRef.current) return;
    const map = L.map(mapContainerRef.current).setView([12.9716, 77.5946], 11);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
    }).addTo(map);
    markersLayerRef.current = L.layerGroup().addTo(map);
    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    const layer = markersLayerRef.current;
    if (!map || !layer) return;
    layer.clearLayers();

    if (facilities.length > 0) {
      const bounds: L.LatLngTuple[] = [];
      facilities.forEach((f: any) => {
        const marker = L.circleMarker([f.latitude, f.longitude], {
          radius: 9,
          color: "#1B4332",
          fillColor: f.verification_status === "verified" ? "#2D6A4F" : "#84CC16",
          fillOpacity: 0.9,
          weight: 2,
        });
        marker.bindPopup(
          `<strong>${f.name}</strong><br/>${f.address}<br/>Status: ${f.verification_status}`
        );
        marker.on("click", () => setSelectedId(f.id));
        marker.addTo(layer);
        bounds.push([f.latitude, f.longitude]);
      });
      if (bounds.length === 1) {
        map.setView(bounds[0], 13);
      } else {
        map.fitBounds(bounds, { padding: [30, 30], maxZoom: 13 });
      }
    }
  }, [facilities]);

  const requestLocationWithConsent = () => {
    if (!navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition(
      (pos) => setCoords({ lat: pos.coords.latitude, lng: pos.coords.longitude }),
      () => setReportNotice("Location permission was denied. You can still search by city or PIN code.")
    );
  };

  const reportInaccuracy = async (id: string) => {
    if (!reportText.trim()) return;
    await apiFetch(`/facilities/${id}/report-inaccuracy`, {
      method: "POST",
      body: JSON.stringify({ notes: reportText }),
    });
    setReportText("");
    setSelectedId(null);
    setReportNotice("Thank you! Facility report logged for verification review.");
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-[#1B4332]">Recycling Facility Discovery Map</h1>
        <p className="text-sm text-gray-600 mt-1">
          Powered by OpenStreetMap. Facilities clearly display verification status and data source; unverified phone numbers are never fabricated.
        </p>
      </div>

      {/* Filters */}
      <div className="bg-white rounded-2xl p-4 border border-emerald-100 shadow-sm grid grid-cols-1 sm:grid-cols-4 gap-3">
        <div className="flex items-center gap-2 border border-emerald-200 rounded-xl px-3 py-2">
          <Search className="w-4 h-4 text-gray-400" />
          <input
            value={city}
            onChange={(e) => setCity(e.target.value)}
            placeholder="City (e.g., Bengaluru)"
            className="w-full text-sm focus:outline-none"
          />
        </div>
        <input
          value={pinCode}
          onChange={(e) => setPinCode(e.target.value)}
          placeholder="PIN code (e.g., 560038)"
          className="border border-emerald-200 rounded-xl px-3 py-2 text-sm focus:outline-none"
        />
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="border border-emerald-200 rounded-xl px-3 py-2 text-sm bg-white"
        >
          <option value="">All Waste Categories</option>
          <option value="wet_waste">Wet Waste / Composting</option>
          <option value="dry_waste">Dry Waste / Recycling</option>
          <option value="e_waste">E-Waste</option>
          <option value="hazardous_household">Hazardous Household</option>
          <option value="special_waste">Special / C&D Waste</option>
        </select>
        <button
          onClick={requestLocationWithConsent}
          className="inline-flex items-center justify-center gap-2 bg-[#ECFDF5] hover:bg-emerald-100 text-[#1B4332] border border-emerald-200 font-semibold rounded-xl px-3 py-2 text-sm"
        >
          <LocateFixed className="w-4 h-4" /> Use My Location
        </button>
      </div>

      {reportNotice && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-900 text-xs rounded-xl p-3">{reportNotice}</div>
      )}

      {/* Map + List */}
      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        <div className="lg:col-span-3 bg-white rounded-3xl overflow-hidden border border-emerald-100 shadow-sm h-[420px]">
          <div ref={mapContainerRef} className="w-full h-full" />
        </div>

        <div className="lg:col-span-2 space-y-3 max-h-[420px] overflow-y-auto pr-1">
          {facilities.map((f: any) => (
            <div key={f.id} className="bg-white rounded-2xl p-4 border border-emerald-100 shadow-sm space-y-2">
              <div className="flex items-start justify-between gap-2">
                <div className="font-bold text-sm text-[#1B4332] flex items-center gap-1.5">
                  <MapPin className="w-4 h-4 text-[#2D6A4F] shrink-0" />
                  <span>{f.name}</span>
                </div>
                <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-100 text-[#1B4332]">
                  {f.verification_status}
                </span>
              </div>
              <div className="text-xs text-gray-700">{f.address} • PIN {f.pin_code}</div>
              <div className="text-xs text-gray-600">
                Hours: {f.operating_hours || "Confirm locally"} • Accepted: {f.accepted_categories.join(", ")}
              </div>
              {f.contact_phone && <div className="text-xs text-[#2D6A4F] font-medium">Phone: {f.contact_phone}</div>}
              <div className="text-[11px] text-gray-500">Source: {f.source}</div>

              <div className="flex flex-wrap items-center gap-3 pt-1">
                <a
                  href={`https://www.openstreetmap.org/directions?to=${f.latitude}%2C${f.longitude}`}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-xs font-semibold text-[#1B4332] hover:underline"
                >
                  <Navigation className="w-3.5 h-3.5" /> Open Navigation
                </a>
                <button
                  onClick={() => setSelectedId(selectedId === f.id ? null : f.id)}
                  className="inline-flex items-center gap-1 text-xs text-amber-700 hover:underline"
                >
                  <Flag className="w-3.5 h-3.5" /> Report Incorrect Info
                </button>
              </div>

              {selectedId === f.id && (
                <div className="pt-2 space-y-2 border-t border-emerald-100">
                  <input
                    value={reportText}
                    onChange={(e) => setReportText(e.target.value)}
                    placeholder="Describe what needs correction..."
                    className="w-full border border-emerald-200 rounded-lg px-2.5 py-1.5 text-xs"
                  />
                  <button
                    onClick={() => void reportInaccuracy(f.id)}
                    className="bg-amber-600 text-white text-xs font-semibold px-3 py-1.5 rounded-lg"
                  >
                    Submit Correction Report
                  </button>
                </div>
              )}
            </div>
          ))}
          {facilities.length === 0 && (
            <div className="bg-white rounded-2xl p-6 border border-emerald-100 text-sm text-gray-500">
              No facilities match your current filter.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

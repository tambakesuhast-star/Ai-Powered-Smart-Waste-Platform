import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Calendar, Flag, MapPin, Plus, Users } from "lucide-react";
import { apiFetch } from "../lib/api";
import { useAuth } from "../context/AuthContext";

export default function CommunityPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [notice, setNotice] = useState<string | null>(null);
  const [showEventForm, setShowEventForm] = useState(false);
  const [eventForm, setEventForm] = useState({
    title: "",
    description: "",
    event_date: "2026-12-20",
    event_time: "08:30 AM - 11:30 AM",
    location: "",
    city: user?.profile?.city || "Bengaluru",
  });
  const [postTitle, setPostTitle] = useState("");
  const [postContent, setPostContent] = useState("");

  const { data: events = [] } = useQuery({
    queryKey: ["community-events"],
    queryFn: () => apiFetch<any[]>("/community/events"),
  });

  const { data: posts = [] } = useQuery({
    queryKey: ["community-posts"],
    queryFn: () => apiFetch<any[]>("/community/posts"),
  });

  const registerVolunteer = async (id: string) => {
    const res = await apiFetch<any>(`/community/events/${id}/register`, { method: "POST" });
    setNotice(res.status === "registered" ? "Registered as volunteer!" : "You are already registered for this event.");
    await qc.invalidateQueries({ queryKey: ["community-events"] });
  };

  const createEvent = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/community/events", { method: "POST", body: JSON.stringify(eventForm) });
    setShowEventForm(false);
    setNotice("Community cleanliness event created!");
    await qc.invalidateQueries({ queryKey: ["community-events"] });
  };

  const createPost = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/community/posts", {
      method: "POST",
      body: JSON.stringify({
        title: postTitle,
        content: postContent,
        post_type: "tip",
        city: user?.profile?.city || "Bengaluru",
      }),
    });
    setPostTitle("");
    setPostContent("");
    setNotice("Tip shared with the community!");
    await qc.invalidateQueries({ queryKey: ["community-posts"] });
  };

  const reportPost = async (postId: string) => {
    await apiFetch(`/community/posts/${postId}/report`, {
      method: "POST",
      body: JSON.stringify({ reason: "Reported by community member for moderation review" }),
    });
    setNotice("Post reported for moderation review.");
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-[#1B4332]">Community & Cleanliness Drives</h1>
          <p className="text-sm text-gray-600 mt-1">
            Join local cleanup drives, volunteer, organize apartment campaigns, and share recycling tips.
          </p>
        </div>
        {user && (
          <button
            onClick={() => setShowEventForm(!showEventForm)}
            className="inline-flex items-center gap-2 bg-[#1B4332] text-white font-semibold px-4 py-2.5 rounded-xl text-sm"
          >
            <Plus className="w-4 h-4" /> Organize Event
          </button>
        )}
      </div>

      {notice && <div className="bg-emerald-50 border border-emerald-200 text-emerald-900 text-xs rounded-xl p-3">{notice}</div>}

      {showEventForm && (
        <form onSubmit={createEvent} className="bg-white rounded-3xl p-6 border border-emerald-200 shadow-sm space-y-3">
          <h2 className="font-bold text-[#1B4332]">Create Cleanliness Event</h2>
          <input
            value={eventForm.title}
            onChange={(e) => setEventForm({ ...eventForm, title: e.target.value })}
            placeholder="Event title (e.g., Park Plastic-Free Cleanup)"
            required
            className="w-full border border-emerald-200 rounded-xl px-3 py-2 text-sm"
          />
          <textarea
            value={eventForm.description}
            onChange={(e) => setEventForm({ ...eventForm, description: e.target.value })}
            placeholder="Describe goals and what volunteers should bring..."
            required
            rows={2}
            className="w-full border border-emerald-200 rounded-xl px-3 py-2 text-sm"
          />
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
            <input type="date" value={eventForm.event_date} onChange={(e) => setEventForm({ ...eventForm, event_date: e.target.value })} className="border border-emerald-200 rounded-xl px-3 py-2 text-sm" />
            <input value={eventForm.event_time} onChange={(e) => setEventForm({ ...eventForm, event_time: e.target.value })} className="border border-emerald-200 rounded-xl px-3 py-2 text-sm" />
            <input value={eventForm.location} onChange={(e) => setEventForm({ ...eventForm, location: e.target.value })} placeholder="Venue / Park" required className="border border-emerald-200 rounded-xl px-3 py-2 text-sm" />
            <input value={eventForm.city} onChange={(e) => setEventForm({ ...eventForm, city: e.target.value })} placeholder="City" required className="border border-emerald-200 rounded-xl px-3 py-2 text-sm" />
          </div>
          <button type="submit" className="bg-[#1B4332] text-white font-bold px-5 py-2.5 rounded-xl text-sm">
            Create Event
          </button>
        </form>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="space-y-4">
          <h2 className="text-lg font-bold text-[#1B4332]">Upcoming Cleanliness Events</h2>
          {events.map((ev: any) => (
            <div key={ev.id} className="bg-white rounded-2xl p-5 border border-emerald-100 shadow-sm space-y-2.5">
              <div className="flex items-start justify-between gap-2">
                <h3 className="font-bold text-[#1B4332]">{ev.title}</h3>
                <span className="text-xs font-semibold bg-[#ECFDF5] text-[#2D6A4F] px-2.5 py-0.5 rounded-full">
                  {ev.registered_count}/{ev.max_volunteers} joined
                </span>
              </div>
              <p className="text-sm text-gray-700">{ev.description}</p>
              <div className="text-xs text-gray-600 flex flex-wrap gap-3">
                <span className="inline-flex items-center gap-1"><Calendar className="w-3.5 h-3.5" /> {ev.event_date} ({ev.event_time})</span>
                <span className="inline-flex items-center gap-1"><MapPin className="w-3.5 h-3.5" /> {ev.location}, {ev.city}</span>
              </div>
              <div className="text-xs text-gray-500">Organizer: {ev.organizer_name}</div>
              {user && (
                <button
                  onClick={() => void registerVolunteer(ev.id)}
                  className="bg-[#1B4332] hover:bg-[#2D6A4F] text-white text-xs font-semibold px-4 py-2 rounded-xl"
                >
                  Register as Volunteer
                </button>
              )}
            </div>
          ))}
        </div>

        <div className="space-y-4">
          <h2 className="text-lg font-bold text-[#1B4332] flex items-center gap-2">
            <Users className="w-5 h-5 text-[#2D6A4F]" /> Recycling Tips & Stories
          </h2>
          {user && (
            <form onSubmit={createPost} className="bg-white rounded-2xl p-4 border border-emerald-100 space-y-2.5">
              <input
                value={postTitle}
                onChange={(e) => setPostTitle(e.target.value)}
                placeholder="Share a practical segregation or composting tip..."
                required
                className="w-full border border-emerald-200 rounded-xl px-3 py-2 text-sm"
              />
              <textarea
                value={postContent}
                onChange={(e) => setPostContent(e.target.value)}
                placeholder="Details..."
                required
                rows={2}
                className="w-full border border-emerald-200 rounded-xl px-3 py-2 text-sm"
              />
              <button type="submit" className="bg-[#2D6A4F] text-white text-xs font-semibold px-4 py-2 rounded-xl">
                Post Tip
              </button>
            </form>
          )}
          {posts.map((p: any) => (
            <div key={p.id} className="bg-white rounded-2xl p-5 border border-emerald-100 shadow-sm space-y-2">
              <div className="flex items-center justify-between">
                <h3 className="font-bold text-sm text-[#1B4332]">{p.title}</h3>
                {user && (
                  <button onClick={() => void reportPost(p.id)} className="text-xs text-gray-400 hover:text-red-600 flex items-center gap-1">
                    <Flag className="w-3 h-3" /> Report
                  </button>
                )}
              </div>
              <p className="text-sm text-gray-700">{p.content}</p>
              <div className="text-xs text-gray-500">By {p.author_name} {p.city ? `• ${p.city}` : ""}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

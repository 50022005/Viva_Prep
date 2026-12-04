"use client";

import { useState } from "react";

type ReviewItem = {
  id: string;
  status: string;
  reason: string;
  created_at: string;
  project_name: string;
  question: string;
  feedback: string;
  score: number | null;
};

export default function ReviewQueuePage() {
  const [token, setToken] = useState("");
  const [items, setItems] = useState<ReviewItem[]>([]);
  const [error, setError] = useState("");

  async function load() {
    setError("");
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/admin/review-queue`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!response.ok) throw new Error(`Request failed (${response.status})`);
      setItems((await response.json()).items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load review queue");
    }
  }

  async function resolve(id: string) {
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/admin/review-queue/${encodeURIComponent(id)}/resolve`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!response.ok) throw new Error(`Request failed (${response.status})`);
      setItems((previous) => previous.map((item) => item.id === id ? { ...item, status: "resolved" } : item));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not resolve review item");
    }
  }

  return (
    <main className="mx-auto max-w-4xl space-y-6 p-6">
      <h1 className="text-2xl font-bold">Feedback review queue</h1>
      <p className="text-sm text-slate-600">Student flags and the associated question, assessment summary, and score.</p>
      <form className="flex gap-2" onSubmit={(event) => { event.preventDefault(); void load(); }}>
        <input aria-label="Admin token" type="password" value={token} onChange={(event) => setToken(event.target.value)} placeholder="Admin token" className="flex-1 rounded border px-3 py-2" />
        <button className="rounded bg-indigo-600 px-4 py-2 text-white">Load</button>
      </form>
      {error && <p role="alert" className="text-rose-700">{error}</p>}
      <ul className="space-y-3">
        {items.map((item) => (
          <li key={item.id} className="space-y-2 rounded-xl border bg-white p-4">
            <div className="flex items-center justify-between gap-2">
              <span className="font-semibold">{item.project_name} · {item.status}</span>
              {item.status === "open" && <button onClick={() => void resolve(item.id)} className="rounded bg-slate-800 px-3 py-1 text-xs text-white">Resolve</button>}
            </div>
            <p className="text-xs text-slate-500">{new Date(item.created_at).toLocaleString()} · {item.reason}</p>
            <p className="text-sm"><strong>Question:</strong> {item.question}</p>
            <p className="text-sm"><strong>Assessment:</strong> {item.feedback || "No summary"} {item.score == null ? "" : `(score ${Math.round(item.score * 100)}%)`}</p>
          </li>
        ))}
      </ul>
      {items.length === 0 && <p className="text-sm text-slate-500">No review items loaded.</p>}
    </main>
  );
}

"use client";

import { useState } from "react";

type Summary = { call_count: number; purposes: Record<string, { count: number; median_latency_ms: number; p95_latency_ms: number; cost_usd: number; error_rate: number; fallback_rate: number; models: string[]; prompt_versions: string[] }> };

export default function ObservabilityPage() {
  const [token, setToken] = useState("");
  const [data, setData] = useState<Summary | null>(null);
  const [error, setError] = useState("");
  async function load() {
    setError("");
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/admin/observability`, { headers: { Authorization: `Bearer ${token}` } });
      if (!response.ok) throw new Error(`Request failed (${response.status})`);
      setData(await response.json());
    } catch (e) { setError(e instanceof Error ? e.message : "Could not load observability data"); }
  }
  return <main className="max-w-5xl mx-auto p-6 space-y-6">
    <h1 className="text-2xl font-bold">Model call observability</h1>
    <p className="text-sm text-slate-600">Aggregated calls include prompt/model versions, latency, cost, errors, and fallback rates. No prompt or student answer content is shown.</p>
    <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); void load(); }}>
      <input aria-label="Admin token" type="password" value={token} onChange={(e) => setToken(e.target.value)} placeholder="Admin token" className="border rounded px-3 py-2 flex-1" />
      <button className="bg-indigo-600 text-white rounded px-4">Load</button>
    </form>
    {error && <p role="alert" className="text-rose-700">{error}</p>}
    {data && <><p>{data.call_count} recorded calls</p><div className="overflow-x-auto"><table className="w-full text-sm border-collapse"><thead><tr>{["Purpose", "Calls", "Median ms", "P95 ms", "Cost USD", "Errors", "Fallbacks", "Models / prompts"].map(x => <th key={x} className="text-left border-b p-2">{x}</th>)}</tr></thead><tbody>{Object.entries(data.purposes).map(([purpose, row]) => <tr key={purpose}><td className="p-2 border-b">{purpose}</td><td className="p-2 border-b">{row.count}</td><td className="p-2 border-b">{row.median_latency_ms.toFixed(1)}</td><td className="p-2 border-b">{row.p95_latency_ms.toFixed(1)}</td><td className="p-2 border-b">{row.cost_usd.toFixed(6)}</td><td className="p-2 border-b">{(row.error_rate * 100).toFixed(1)}%</td><td className="p-2 border-b">{(row.fallback_rate * 100).toFixed(1)}%</td><td className="p-2 border-b">{row.models.join(", ")} / {row.prompt_versions.join(", ")}</td></tr>)}</tbody></table></div></>}
  </main>;
}

"use client";

import React, { useState, useEffect } from "react";
import { getResultsSummary } from "../../lib/api";

export default function ResultsPage() {
  const [summary, setSummary] = useState<Record<string, any>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      try {
        const data = await getResultsSummary();
        setSummary(data || {});
      } catch (e) {
        console.error("Failed to load evaluation summary:", e);
        setError(e instanceof Error ? e.message : "Failed to load evaluation summary");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const sections = [
    ["retrieval", "Retrieval Strategy Benchmark"],
    ["question_quality", "Question Quality & Grounding"],
    ["scoring", "Answer Scoring & Human Consensus"],
    ["followup", "Follow-up Quality"],
    ["injection", "Safety & Injection Resilience"],
    ["perf", "Performance"],
    ["model_comparison", "Model Comparison"],
    ["agreement", "Human Rater Agreement"],
    ["failures", "Failure Analysis"],
  ] as const;

  const hasResults = sections.some(([key]) => summary[key] != null);

  return (
    <div className="max-w-5xl mx-auto space-y-8">
      <div>
        <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight">
          System Evaluation &amp; Benchmark Results
        </h1>
        <p className="text-sm text-slate-600 mt-2 max-w-2xl">
          Quantitative evaluation across syntax-aware retrieval strategies, evidence-grounded
          question generation, deterministic answer scoring, and safety injection resilience.
        </p>
      </div>

      {/* Notice Banner */}
      <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 text-xs flex items-start gap-3">
        <span className="font-bold text-amber-600 text-base">&bull;</span>
        <div>
          <span className="font-bold">Non-Negotiable Rule Enforced:</span> Every metric is produced
          deterministically by evaluation scripts in <code className="font-mono">eval/</code>.
          Uncomputed metrics requiring human inter-rater consensus are strictly labelled{" "}
          <span className="font-bold">AWAITING HUMAN LABELS</span>.
        </div>
      </div>

      {loading ? (
        <div className="text-center py-12 text-slate-500">Loading evaluation files...</div>
      ) : error ? (
        <div className="p-4 rounded-xl border border-rose-200 bg-rose-50 text-rose-700 text-sm">{error}</div>
      ) : !hasResults ? (
        <div className="p-6 rounded-xl border border-amber-200 bg-amber-50 text-amber-900">
          <h2 className="font-bold">AWAITING HUMAN LABELS / NO COMPLETED RUN</h2>
          <p className="text-sm mt-2">
            No evaluation summary JSON files are currently available. Run the scripts in <code>eval/scripts/</code> to generate results.
          </p>
        </div>
      ) : (
        sections.map(([key, title]) => (
          <div key={key} className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-3">
            <h2 className="text-lg font-bold text-slate-900">{title}</h2>
            {summary[key] ? (
              <pre className="text-xs bg-slate-50 border border-slate-200 rounded-lg p-4 overflow-auto">
                {JSON.stringify(summary[key], null, 2)}
              </pre>
            ) : (
              <p className="text-sm text-amber-700">NOT COMPUTED - awaiting a completed evaluation run.</p>
            )}
          </div>
        ))
      )}
    </div>
  );
}

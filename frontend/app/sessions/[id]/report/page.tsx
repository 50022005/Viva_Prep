"use client";

import React, { useState, useEffect } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { getSessionReport, SessionReportData } from "../../../../lib/api";

export default function SessionReportPage() {
  const params = useParams();
  const sessionId = params.id as string;

  const [report, setReport] = useState<SessionReportData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      try {
        const data = await getSessionReport(sessionId);
        setReport(data);
      } catch (err: any) {
        setError(err.message || "Failed to load session report");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [sessionId]);

  if (loading) {
    return (
      <div className="text-center py-20 text-slate-500">
        <div className="w-8 h-8 border-4 border-indigo-600 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
        Generating deterministic session report...
      </div>
    );
  }

  if (!report || error) {
    return (
      <div className="text-center py-20 text-rose-600">
        {error || "Report could not be retrieved."}
      </div>
    );
  }

  const scorePercentage = Math.round(report.overall_score * 100);

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      {/* Header and Summary */}
      <div className="bg-white rounded-xl border border-slate-200 p-6 md:p-8 shadow-sm space-y-6">
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 border-b border-slate-100 pb-6">
          <div>
            <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
              VivaPrep Official Session Report
            </span>
            <h1 className="text-2xl font-extrabold text-slate-900 mt-1">
              Implementation Assessment Summary
            </h1>
            <p className="text-xs font-mono text-slate-500 mt-1">Session ID: {report.session_id}</p>
          </div>

          <div className="flex items-center gap-4 bg-slate-50 p-4 rounded-xl border border-slate-100">
            <div className="text-right">
              <div className="text-xs text-slate-500 font-semibold uppercase">Overall Score</div>
              <div className="text-xs text-slate-400">Implementation Understanding</div>
            </div>
            <div
              className={`w-16 h-16 rounded-full flex items-center justify-center font-black text-2xl text-white shadow-sm ${
                scorePercentage >= 75
                  ? "bg-emerald-600"
                  : scorePercentage >= 50
                  ? "bg-amber-500"
                  : "bg-rose-600"
              }`}
            >
              {scorePercentage}%
            </div>
          </div>
        </div>

        {/* Narrative Summary */}
        <div className="p-4 rounded-lg bg-indigo-50 border border-indigo-100 text-sm text-indigo-950 leading-relaxed">
          {report.summary}
        </div>

        {report.time_limit_seconds !== null && <section className="space-y-3">
          <h3 className="text-xs font-bold text-slate-700 uppercase tracking-wider">Timed mock viva</h3>
          <p className="text-sm text-slate-600">Elapsed {Math.floor(report.elapsed_seconds / 60)}m {report.elapsed_seconds % 60}s of {Math.floor(report.time_limit_seconds / 60)}m allowed</p>
          <ul className="space-y-2">{report.time_per_question.map((item) => <li key={item.question_id} className="flex justify-between gap-4 rounded-lg bg-slate-50 p-3 text-xs">
            <span>{item.question}</span><span className="shrink-0 font-semibold">{Math.floor(item.seconds / 60)}m {item.seconds % 60}s</span>
          </li>)}</ul>
        </section>}

        {/* Score Category Breakdown */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 pt-2">
          {/* Categories */}
          <div className="space-y-3">
            <h3 className="text-xs font-bold text-slate-700 uppercase tracking-wider">
              Score by Evaluation Category
            </h3>
            <div className="space-y-2">
              {Object.entries(report.category_scores).map(([cat, score]) => (
                <div key={cat} className="space-y-1">
                  <div className="flex justify-between text-xs font-medium text-slate-700 capitalize">
                    <span>{cat.replace("_", " ")}</span>
                    <span className="font-bold">{Math.round(score * 100)}%</span>
                  </div>
                  <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
                    <div
                      className="bg-indigo-600 h-2 rounded-full transition-all duration-500"
                      style={{ width: `${Math.round(score * 100)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Difficulties */}
          <div className="space-y-3">
            <h3 className="text-xs font-bold text-slate-700 uppercase tracking-wider">
              Score by Question Difficulty
            </h3>
            <div className="space-y-2">
              {Object.entries(report.difficulty_scores).map(([diff, score]) => (
                <div key={diff} className="space-y-1">
                  <div className="flex justify-between text-xs font-medium text-slate-700 capitalize">
                    <span>{diff}</span>
                    <span className="font-bold">{Math.round(score * 100)}%</span>
                  </div>
                  <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
                    <div
                      className="bg-emerald-600 h-2 rounded-full transition-all duration-500"
                      style={{ width: `${Math.round(score * 100)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Priority Revision Topics */}
      <div className="bg-white rounded-xl border border-slate-200 p-6 md:p-8 shadow-sm space-y-4">
        <h2 className="text-lg font-bold text-slate-900">
          Targeted Revision Recommendations (Lowest Performing Code Units)
        </h2>
        <p className="text-xs text-slate-500">
          Focus your viva preparation on these specific components and logic paths:
        </p>

        <div className="grid grid-cols-1 gap-3 pt-2">
          {report.revision_topics.map((rev) => (
            <div
              key={rev.unit_id}
              className="p-4 rounded-lg bg-slate-50 border border-slate-200 space-y-2"
            >
              <div className="flex justify-between items-start">
                <div>
                  <h4 className="font-bold text-sm text-slate-900">{rev.qualified_name}</h4>
                  <div className="text-xs font-mono text-indigo-600 mt-0.5">{rev.reference}</div>
                </div>
                <span className="text-xs font-bold px-2 py-0.5 rounded bg-slate-200 text-slate-800">
                  Avg: {Math.round(rev.average_score * 100)}%
                </span>
              </div>
              <p className="text-xs text-slate-600">{rev.recommendation}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Missed Key Points */}
      {report.missed_key_points.length > 0 && (
        <div className="bg-white rounded-xl border border-slate-200 p-6 md:p-8 shadow-sm space-y-4">
          <h2 className="text-lg font-bold text-slate-900">
            Unmet Key Points &amp; Technical Omissions
          </h2>

          <div className="space-y-3">
            {report.missed_key_points.map((kp, idx) => (
              <div
                key={idx}
                className="p-3.5 rounded-lg border border-rose-100 bg-rose-50/50 space-y-1.5 text-xs"
              >
                <div className="flex justify-between items-center">
                  <span className="font-bold text-rose-800 uppercase text-[10px]">
                    Status: {kp.status}
                  </span>
                  {kp.evidence_ref && (
                    <span className="font-mono text-[11px] text-slate-500">
                      {kp.evidence_ref}
                    </span>
                  )}
                </div>
                <p className="font-medium text-slate-800">{kp.statement}</p>
                <p className="text-slate-500 italic">Prompted by: &ldquo;{kp.question_text}&rdquo;</p>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="flex justify-between items-center pt-4">
        <Link
          href="/"
          className="text-xs font-semibold text-indigo-600 hover:text-indigo-800 transition"
        >
          &larr; Ingest Another Project
        </Link>

        <Link
          href="/results"
          className="px-5 py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-xs transition shadow-sm"
        >
          View System Evaluation Harness &rarr;
        </Link>
      </div>
    </div>
  );
}

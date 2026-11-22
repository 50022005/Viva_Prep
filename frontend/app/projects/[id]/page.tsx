"use client";

import React, { useState, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import { getProject, createSession, ProjectData } from "../../../lib/api";

const CATEGORIES = [
  { id: "code_understanding", label: "Code Understanding" },
  { id: "debugging", label: "Debugging & Error Handling" },
  { id: "design_justification", label: "Design Justification" },
  { id: "technical_alternatives", label: "Technical Alternatives" },
  { id: "implementation_decisions", label: "Implementation Decisions" },
  { id: "evaluation_methodology", label: "Evaluation Methodology" },
];

export default function ProjectSetupPage() {
  const params = useParams();
  const router = useRouter();
  const projectId = params.id as string;

  const [project, setProject] = useState<ProjectData | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Form states
  const [difficulty, setDifficulty] = useState("intermediate");
  const [selectedCategories, setSelectedCategories] = useState<string[]>([]);
  const [maxQuestions, setMaxQuestions] = useState(6);

  useEffect(() => {
    async function load() {
      try {
        const data = await getProject(projectId);
        setProject(data);
      } catch (err: any) {
        setError(err.message || "Failed to load project");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [projectId]);

  function toggleCategory(catId: string) {
    setSelectedCategories((prev) =>
      prev.includes(catId) ? prev.filter((c) => c !== catId) : [...prev, catId]
    );
  }

  async function handleStartViva(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);

    try {
      const session = await createSession({
        project_id: projectId,
        difficulty,
        focus_categories: selectedCategories,
        max_questions: maxQuestions,
      });
      router.push(`/sessions/${session.id}`);
    } catch (err: any) {
      setError(err.message || "Failed to initialize viva session");
      setSubmitting(false);
    }
  }

  if (loading) {
    return (
      <div className="text-center py-20 text-slate-500">
        <div className="w-8 h-8 border-4 border-indigo-600 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
        Loading project index...
      </div>
    );
  }

  if (!project) {
    return (
      <div className="text-center py-20 text-rose-600">
        Project not found.
      </div>
    );
  }

  return (
    <div className="max-w-3xl mx-auto space-y-8">
      {/* Project Overview Card */}
      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
        <div className="flex justify-between items-start mb-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">{project.name}</h1>
            <p className="text-xs text-slate-500 font-mono mt-1">
              Commit: {project.commit_sha}
            </p>
          </div>
          <span className="text-xs px-2.5 py-1 rounded-full bg-emerald-100 text-emerald-800 font-semibold capitalize">
            {project.status}
          </span>
        </div>

        <div className="grid grid-cols-3 gap-3 text-center text-sm py-3 bg-slate-50 rounded-lg">
          <div>
            <div className="text-xl font-bold text-indigo-600">{project.code_units_count}</div>
            <div className="text-xs text-slate-500">Code Units</div>
          </div>
          <div>
            <div className="text-xl font-bold text-indigo-600">{project.edges_count}</div>
            <div className="text-xs text-slate-500">Graph Edges</div>
          </div>
          <div>
            <div className="text-xl font-bold text-indigo-600">{project.report_chunks_count}</div>
            <div className="text-xs text-slate-500">Report Chunks</div>
          </div>
        </div>
      </div>

      {/* Viva Configuration Form */}
      <div className="bg-white rounded-xl border border-slate-200 p-6 md:p-8 shadow-sm">
        <h2 className="text-lg font-bold text-slate-900 mb-6">
          Configure Your Oral Viva
        </h2>

        <form onSubmit={handleStartViva} className="space-y-6">
          <div>
            <label className="block text-sm font-semibold text-slate-700 mb-2">
              Initial Difficulty
            </label>
            <div className="grid grid-cols-3 gap-3">
              {["introductory", "intermediate", "advanced"].map((d) => (
                <button
                  key={d}
                  type="button"
                  onClick={() => setDifficulty(d)}
                  className={`py-2 px-3 rounded-lg text-xs font-semibold capitalize border transition ${
                    difficulty === d
                      ? "bg-indigo-600 border-indigo-600 text-white shadow-sm"
                      : "bg-white border-slate-300 text-slate-700 hover:bg-slate-50"
                  }`}
                >
                  {d}
                </button>
              ))}
            </div>
            <p className="text-xs text-slate-500 mt-1">
              Difficulty adapts automatically based on answer precision.
            </p>
          </div>

          <div>
            <label className="block text-sm font-semibold text-slate-700 mb-2">
              Focus Categories (Optional)
            </label>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              {CATEGORIES.map((cat) => {
                const checked = selectedCategories.includes(cat.id);
                return (
                  <label
                    key={cat.id}
                    className={`flex items-center gap-3 p-3 rounded-lg border text-xs font-medium cursor-pointer transition ${
                      checked
                        ? "bg-indigo-50 border-indigo-300 text-indigo-900"
                        : "border-slate-200 text-slate-700 hover:bg-slate-50"
                    }`}
                  >
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() => toggleCategory(cat.id)}
                      className="rounded text-indigo-600 focus:ring-indigo-500 h-4 w-4"
                    />
                    {cat.label}
                  </label>
                );
              })}
            </div>
            <p className="text-xs text-slate-500 mt-1">
              Leave unselected to cover all categories evenly.
            </p>
          </div>

          <div>
            <label className="block text-sm font-semibold text-slate-700 mb-1">
              Max Viva Topics: {maxQuestions}
            </label>
            <input
              type="range"
              min="2"
              max="10"
              value={maxQuestions}
              onChange={(e) => setMaxQuestions(parseInt(e.target.value))}
              className="w-full accent-indigo-600"
            />
            <div className="flex justify-between text-xs text-slate-400">
              <span>2 topics (quick)</span>
              <span>6 topics (standard)</span>
              <span>10 topics (in-depth)</span>
            </div>
          </div>

          {error && (
            <div className="p-4 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-sm">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full py-3 px-4 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-sm transition shadow-sm disabled:opacity-50"
          >
            {submitting ? "Starting Viva..." : "Begin Viva Examination &rarr;"}
          </button>
        </form>
      </div>
    </div>
  );
}

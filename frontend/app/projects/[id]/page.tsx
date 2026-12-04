"use client";

import React, { useState, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import { analyzeReport, answerMutationChallenge, compareProjectVersions, createExplainSession, createMutationChallenge, createSession, getProject, getProjectProgress, getProjectQuestionBank, getProjectUnits, getProjectVersions, getReportClaims, getRevisionPlan, reaskChangedQuestion, CodeUnitOptionData, MutationChallengeData, ProjectData, ProjectQuestionData, ProjectVersionData, ProgressData, RevisionPlanItemData, reindexProject, ReportClaimData, VersionComparisonData } from "../../../lib/api";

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
  const [timeLimitSeconds, setTimeLimitSeconds] = useState(0);
  const [claims, setClaims] = useState<ReportClaimData[]>([]);
  const [analyzing, setAnalyzing] = useState(false);
  const [versions, setVersions] = useState<ProjectVersionData[]>([]);
  const [newCommit, setNewCommit] = useState("");
  const [reindexing, setReindexing] = useState(false);
  const [bank, setBank] = useState<ProjectQuestionData[]>([]);
  const [missedOnly, setMissedOnly] = useState(false);
  const [bankCategory, setBankCategory] = useState("");
  const [bankUnit, setBankUnit] = useState("");
  const [progress, setProgress] = useState<ProgressData | null>(null);
  const [revisionPlan, setRevisionPlan] = useState<RevisionPlanItemData[]>([]);
  const [units, setUnits] = useState<CodeUnitOptionData[]>([]);
  const [selectedUnit, setSelectedUnit] = useState("");
  const [explainStarting, setExplainStarting] = useState(false);
  const [mutation, setMutation] = useState<MutationChallengeData | null>(null);
  const [mutationResult, setMutationResult] = useState<{ correct: boolean; explanation: string; reference: string | null } | null>(null);
  const [mutationStarting, setMutationStarting] = useState(false);
  const [comparisonBaseId, setComparisonBaseId] = useState("");
  const [comparison, setComparison] = useState<VersionComparisonData | null>(null);
  const [comparing, setComparing] = useState(false);

  useEffect(() => {
    async function load() {
      try {
        const data = await getProject(projectId);
        setProject(data);
        const versionData = await getProjectVersions(projectId);
        setVersions(versionData.versions);
        setComparisonBaseId(versionData.versions.find((version) => version.id !== projectId)?.id ?? "");
        const [bankData, progressData, planData] = await Promise.all([
          getProjectQuestionBank(projectId), getProjectProgress(projectId), getRevisionPlan(projectId),
        ]);
        setBank(bankData.questions);
        setProgress(progressData);
        setRevisionPlan(planData.items);
        const unitData = await getProjectUnits(projectId);
        setUnits(unitData.units);
        setSelectedUnit(unitData.units[0]?.id ?? "");
        const savedClaims = await getReportClaims(projectId);
        setClaims(savedClaims.claims);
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

  async function handleAnalyzeReport() {
    setAnalyzing(true);
    setError(null);
    try {
      const result = await analyzeReport(projectId);
      setClaims(result.claims);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Report analysis failed");
    } finally {
      setAnalyzing(false);
    }
  }

  async function handleReindex(e: React.FormEvent) {
    e.preventDefault();
    setReindexing(true);
    setError(null);
    try {
      const version = await reindexProject(projectId, newCommit.trim());
      router.push(`/projects/${version.id}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not create project version");
      setReindexing(false);
    }
  }

  async function handleMissedFilter(enabled: boolean) {
    setMissedOnly(enabled);
    try {
      const result = await getProjectQuestionBank(projectId, enabled, bankCategory, bankUnit);
      setBank(result.questions);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not load question bank");
    }
  }

  async function handleQuestionFilter(category: string, unitId: string) {
    setBankCategory(category);
    setBankUnit(unitId);
    try {
      const result = await getProjectQuestionBank(projectId, missedOnly, category, unitId);
      setBank(result.questions);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not filter question bank");
    }
  }

  async function handleExplainMode() {
    if (!selectedUnit) return;
    setExplainStarting(true);
    setError(null);
    try {
      const session = await createExplainSession(projectId, selectedUnit, difficulty);
      router.push(`/sessions/${session.id}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not start explain mode");
      setExplainStarting(false);
    }
  }

  async function handleCreateMutation() {
    if (!selectedUnit) return;
    setMutationStarting(true);
    setMutationResult(null);
    setError(null);
    try {
      setMutation(await createMutationChallenge(projectId, selectedUnit));
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not create mutation challenge");
    } finally {
      setMutationStarting(false);
    }
  }

  async function handleMutationAnswer(answer: string) {
    if (!mutation) return;
    try {
      setMutationResult(await answerMutationChallenge(projectId, mutation.id, answer));
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not submit mutation answer");
    }
  }

  async function handleCompareVersions() {
    if (!comparisonBaseId) return;
    setComparing(true);
    setError(null);
    try {
      setComparison(await compareProjectVersions(projectId, comparisonBaseId));
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not compare project versions");
    } finally {
      setComparing(false);
    }
  }

  async function handleReask(questionId: string) {
    try {
      const session = await reaskChangedQuestion(projectId, questionId);
      router.push(`/sessions/${session.id}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not re-ask this question");
    }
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
        time_limit_seconds: timeLimitSeconds || null,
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

      <section className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div>
          <h2 className="text-lg font-bold text-slate-900">Project versions</h2>
          <p className="text-sm text-slate-500">Each version keeps its own code index and sessions stay attached to the commit they used.</p>
        </div>
        <form onSubmit={handleReindex} className="flex flex-col sm:flex-row gap-2">
          <input aria-label="New commit SHA" value={newCommit} onChange={(event) => setNewCommit(event.target.value)}
            pattern="[0-9a-fA-F]{40}" minLength={40} maxLength={40} required placeholder="40-character commit SHA"
            className="flex-1 rounded-lg border border-slate-300 px-3 py-2 font-mono text-sm" />
          <button disabled={reindexing || project.status !== "ready"} className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">
            {reindexing ? "Starting index…" : "Index this commit"}
          </button>
        </form>
        {versions.length > 0 && <ul className="space-y-2 text-sm">{versions.map((version) => (
          <li key={version.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-slate-50 p-3">
            <a href={`/projects/${version.id}`} className="font-mono text-indigo-700 hover:underline">{version.commit_sha} · {version.status}</a>
            <span className="text-xs text-slate-500">{new Date(version.created_at).toLocaleString()}</span>
          </li>
        ))}</ul>}
      </section>

      {versions.filter((version) => version.id !== projectId).length > 0 && <section className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
        <h2 className="text-lg font-bold text-slate-900">Compare with an earlier commit</h2>
        <div className="flex flex-col sm:flex-row gap-2">
          <select value={comparisonBaseId} onChange={(event) => setComparisonBaseId(event.target.value)} className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm">
            {versions.filter((version) => version.id !== projectId).map((version) => <option key={version.id} value={version.id}>{version.commit_sha} · {version.status}</option>)}
          </select>
          <button type="button" onClick={handleCompareVersions} disabled={comparing || project.status !== "ready"} className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">{comparing ? "Comparing…" : "Compare versions"}</button>
        </div>
        {comparison && <div className="space-y-4">
          <div><h3 className="font-semibold text-slate-800">Code unit changes</h3>
            {comparison.unit_changes.length ? <ul className="mt-2 space-y-1 text-sm">{comparison.unit_changes.map((change) => <li key={`${change.status}:${change.qualified_name}`}><span className="font-semibold capitalize">{change.status}</span> · {change.qualified_name} <span className="text-slate-500">{change.file_path}</span></li>)}</ul> : <p className="mt-1 text-sm text-slate-500">No code unit changes detected.</p>}
          </div>
          <div><h3 className="font-semibold text-slate-800">Category score change</h3>
            {Object.entries(comparison.category_score_changes).length ? <ul className="mt-2 grid gap-2 sm:grid-cols-2">{Object.entries(comparison.category_score_changes).map(([category, scores]) => <li key={category} className="rounded-lg bg-slate-50 p-3 text-sm">{category.replaceAll("_", " ")}: {scores.base === null ? "—" : `${Math.round(scores.base * 100)}%`} → {scores.newer === null ? "—" : `${Math.round(scores.newer * 100)}%`}</li>)}</ul> : <p className="text-sm text-slate-500">No answered questions in both versions yet.</p>}
          </div>
          <div><h3 className="font-semibold text-slate-800">Questions attached to changed functions</h3>
            {comparison.affected_questions.length ? <ul className="space-y-2">{comparison.affected_questions.map((question) => <li key={question.id} className="rounded-lg border border-slate-200 p-3 text-sm">
              <p>{question.text}</p><button type="button" onClick={() => handleReask(question.id)} className="mt-2 text-xs font-semibold text-indigo-700 underline">Re-ask using this commit</button>
            </li>)}</ul> : <p className="text-sm text-slate-500">No past questions refer to changed functions.</p>}
          </div>
        </div>}
      </section>}

      <section className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
        <h2 className="text-lg font-bold text-slate-900">Progress and revision</h2>
        <p className="text-sm text-slate-600">{progress?.answered_count ?? 0} answers recorded</p>
        {progress && Object.keys(progress.category_scores).length > 0 && <ul className="grid gap-2 sm:grid-cols-2">
          {Object.entries(progress.category_scores).map(([category, score]) => <li key={category} className="rounded-lg bg-slate-50 p-3 text-sm">
            <span className="font-medium">{category.replaceAll("_", " ")}</span><span className="float-right font-semibold">{Math.round(score * 100)}%</span>
          </li>)}
        </ul>}
        <h3 className="font-semibold text-slate-800">Revision priorities</h3>
        {revisionPlan.length ? <ol className="list-decimal space-y-2 pl-5 text-sm">{revisionPlan.map((item) => <li key={item.unit_id}>
          <span className="font-medium">{item.qualified_name}</span> <span className="text-slate-500">({item.reference}; average {Math.round(item.average_score * 100)}%)</span>
          <p className="mt-1 text-slate-700">{item.explanation}</p>
          <p className="mt-1 text-xs text-slate-500">Evidence: {item.explanation_refs.join(", ")} · {item.explanation_source === "llm" ? "AI explanation" : "Evidence-only fallback"}</p>
        </li>)}</ol> : <p className="text-sm text-slate-500">Answer viva questions to build a code linked revision plan.</p>}
      </section>

      <section className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex items-center justify-between gap-3"><h2 className="text-lg font-bold text-slate-900">Question bank</h2>
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={missedOnly} onChange={(event) => handleMissedFilter(event.target.checked)} /> Missed only</label>
        </div>
        <div className="grid gap-2 sm:grid-cols-2">
          <select aria-label="Filter questions by category" value={bankCategory} onChange={(event) => handleQuestionFilter(event.target.value, bankUnit)} className="rounded-lg border border-slate-300 px-3 py-2 text-sm">
            <option value="">All categories</option>{CATEGORIES.map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}
          </select>
          <select aria-label="Filter questions by function" value={bankUnit} onChange={(event) => handleQuestionFilter(bankCategory, event.target.value)} className="rounded-lg border border-slate-300 px-3 py-2 text-sm">
            <option value="">All functions</option>{units.map((unit) => <option key={unit.id} value={unit.id}>{unit.qualified_name}</option>)}
          </select>
        </div>
        {bank.length ? <ul className="space-y-3">{bank.map((question) => <li key={question.id} className="rounded-lg border border-slate-200 p-3">
          <p className="text-sm font-medium">{question.text}</p><p className="mt-1 text-xs text-slate-500">{question.category.replaceAll("_", " ")} · {question.difficulty}{question.score !== null ? ` · score ${Math.round(question.score * 100)}%` : " · unanswered"}</p>
          {question.evidence_unit_ids.length > 0 && <p className="mt-1 text-xs text-slate-500">Evidence: {question.evidence_unit_ids.map((id) => { const unit = units.find((item) => item.id === id); return unit ? `${unit.file_path}:${unit.start_line}-${unit.end_line} @ ${project.commit_sha.slice(0, 7)}` : null; }).filter(Boolean).join(" · ")}</p>}
          <a className="mt-2 inline-block text-xs font-semibold text-indigo-700 hover:underline" href={`/sessions/${question.session_id}`}>Open session</a>
        </li>)}</ul> : <p className="text-sm text-slate-500">No matching questions yet.</p>}
      </section>

      {project.report_chunks_count > 0 && (
        <section className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold text-slate-900">Report and code check</h2>
              <p className="text-sm text-slate-500">Claims are checked against commit {project.commit_sha.slice(0, 7)}.</p>
            </div>
            <button type="button" onClick={handleAnalyzeReport} disabled={analyzing || project.status !== "ready"}
              className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">
              {analyzing ? "Checking report…" : "Analyze report"}
            </button>
          </div>
          {claims.length > 0 ? (
            <ul className="space-y-3">
              {claims.map((item) => (
                <li key={item.id} className="rounded-lg border border-slate-200 p-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-sm font-medium text-slate-900">{item.claim}</span>
                    <span className={`rounded-full px-2 py-1 text-xs font-semibold ${item.status === "supported" ? "bg-emerald-100 text-emerald-800" : item.status === "contradicted" ? "bg-rose-100 text-rose-800" : "bg-amber-100 text-amber-800"}`}>
                      {item.status}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-slate-500">{item.kind}: {item.value}{item.report_page ? ` · report page ${item.report_page}` : ""}</p>
                  {item.evidence.length > 0 && <p className="mt-1 text-xs text-slate-600">Code evidence: {item.evidence.join(", ")}</p>}
                </li>
              ))}
            </ul>
          ) : <p className="text-sm text-slate-500">No analyzed claims yet. Analysis requires a readable report.</p>}
        </section>
      )}

      <section className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-3">
        <h2 className="text-lg font-bold text-slate-900">Mutation debugging</h2>
        <p className="text-sm text-slate-500">A safe change is applied to a temporary copy of a function. Your indexed source stays unchanged.</p>
        <button type="button" onClick={handleCreateMutation} disabled={!selectedUnit || mutationStarting || project.status !== "ready"} className="rounded-lg bg-slate-800 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">
          {mutationStarting ? "Preparing…" : "Create mutation question"}
        </button>
        {mutation && <div className="space-y-3">
          <p className="text-sm font-medium">{mutation.question} <span className="text-xs text-slate-500">({mutation.reference})</span></p>
          <pre className="max-h-80 overflow-auto rounded-lg bg-slate-950 p-4 text-xs text-slate-100"><code>{mutation.mutated_source}</code></pre>
          {!mutationResult ? <div className="flex flex-wrap gap-2">{mutation.options.map((option) => <button key={option} onClick={() => handleMutationAnswer(option)} className="rounded-lg border border-slate-300 px-3 py-2 text-xs hover:bg-slate-50">{option.replaceAll("_", " ")}</button>)}</div> : <p className={`text-sm font-semibold ${mutationResult.correct ? "text-emerald-700" : "text-rose-700"}`}>{mutationResult.correct ? "Correct." : "Not quite."} {mutationResult.explanation} · {mutationResult.reference}</p>}
        </div>}
      </section>

      {/* Viva Configuration Form */}
      <section className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-3">
        <h2 className="text-lg font-bold text-slate-900">Explain a function</h2>
        <p className="text-sm text-slate-500">Choose a code unit and explain its behavior, control flow, and place in the call graph.</p>
        <div className="flex flex-col sm:flex-row gap-2">
          <select aria-label="Function to explain" value={selectedUnit} onChange={(event) => setSelectedUnit(event.target.value)} className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm">
            {units.map((unit) => <option key={unit.id} value={unit.id}>{unit.qualified_name} — {unit.file_path}:{unit.start_line}</option>)}
          </select>
          <button type="button" onClick={handleExplainMode} disabled={!selectedUnit || explainStarting || project.status !== "ready"} className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">
            {explainStarting ? "Starting…" : "Start explain mode"}
          </button>
        </div>
      </section>

      <div className="bg-white rounded-xl border border-slate-200 p-6 md:p-8 shadow-sm">
        <h2 className="text-lg font-bold text-slate-900 mb-6">
          Configure Your Oral Viva
        </h2>

        <form onSubmit={handleStartViva} className="space-y-6">
          <div>
            <label className="block text-sm font-semibold text-slate-700 mb-2">Mock viva timer</label>
            <select value={timeLimitSeconds} onChange={(event) => setTimeLimitSeconds(Number(event.target.value))} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
              <option value={0}>Practice without a timer</option>
              <option value={900}>Timed mock viva · 15 minutes</option>
              <option value={1800}>Timed mock viva · 30 minutes</option>
              <option value={3600}>Timed mock viva · 60 minutes</option>
            </select>
          </div>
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

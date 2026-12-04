"use client";

import React, { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import {
  AuthUserData,
  createProject,
  deleteGitHubToken,
  getCurrentUser,
  getGitHubTokenStatus,
  getProject,
  login,
  logout,
  ProjectData,
  register,
  saveGitHubToken,
} from "../lib/api";

export default function HomePage() {
  const router = useRouter();
  const [repoUrl, setRepoUrl] = useState("");
  const [commitSha, setCommitSha] = useState("");
  const [reportFile, setReportFile] = useState<File | null>(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [project, setProject] = useState<ProjectData | null>(null);
  const [user, setUser] = useState<AuthUserData | null>(null);
  const [authChecking, setAuthChecking] = useState(true);
  const [authMode, setAuthMode] = useState<"login" | "register">("register");
  const [authEmail, setAuthEmail] = useState("");
  const [authPassword, setAuthPassword] = useState("");
  const [authError, setAuthError] = useState<string | null>(null);
  const [authSubmitting, setAuthSubmitting] = useState(false);
  const [githubToken, setGithubToken] = useState("");
  const [githubTokenConfigured, setGithubTokenConfigured] = useState(false);
  const [githubTokenMessage, setGithubTokenMessage] = useState("");
  const [githubTokenBusy, setGithubTokenBusy] = useState(false);

  useEffect(() => {
    if (!window.localStorage.getItem("vivaprep_access_token")) {
      setAuthChecking(false);
      return;
    }
    getCurrentUser()
      .then(setUser)
      .catch(() => logout())
      .finally(() => setAuthChecking(false));
  }, []);

  useEffect(() => {
    if (!user) return;
    getGitHubTokenStatus().then((result) => setGithubTokenConfigured(result.configured)).catch(() => setGithubTokenConfigured(false));
  }, [user]);

  async function handleAuthSubmit(e: React.FormEvent) {
    e.preventDefault();
    setAuthSubmitting(true);
    setAuthError(null);
    try {
      const account = authMode === "register"
        ? await register(authEmail, authPassword)
        : await login(authEmail, authPassword);
      setUser(account);
      setAuthPassword("");
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setAuthSubmitting(false);
    }
  }

  // Status polling for ingesting project
  useEffect(() => {
    if (!project || project.status === "ready" || project.status === "failed") {
      return;
    }

    const interval = setInterval(async () => {
      try {
        const updated = await getProject(project.id);
        setProject(updated);
        if (updated.status === "ready") {
          clearInterval(interval);
        }
      } catch (e) {
        console.error("Polling error:", e);
      }
    }, 1500);

    return () => clearInterval(interval);
  }, [project]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!repoUrl.trim()) return;

    setLoading(true);
    setError(null);
    setProject(null);

    const formData = new FormData();
    formData.append("repo_url", repoUrl.trim());
    if (commitSha.trim()) {
      formData.append("commit_sha", commitSha.trim());
    }
    if (reportFile) {
      formData.append("report", reportFile);
    }

    try {
      const proj = await createProject(formData);
      setProject(proj);
    } catch (err: any) {
      setError(err.message || "Failed to start ingestion");
    } finally {
      setLoading(false);
    }
  }

  async function handleSaveGithubToken(e: React.FormEvent) {
    e.preventDefault();
    setGithubTokenBusy(true);
    setGithubTokenMessage("");
    try {
      await saveGitHubToken(githubToken);
      setGithubToken("");
      setGithubTokenConfigured(true);
      setGithubTokenMessage("Read-only token saved securely.");
    } catch (err) {
      setGithubTokenMessage(err instanceof Error ? err.message : "Could not save token");
    } finally {
      setGithubTokenBusy(false);
    }
  }

  async function handleDeleteGithubToken() {
    setGithubTokenBusy(true);
    setGithubTokenMessage("");
    try {
      await deleteGitHubToken();
      setGithubTokenConfigured(false);
      setGithubTokenMessage("Saved GitHub token removed.");
    } catch (err) {
      setGithubTokenMessage(err instanceof Error ? err.message : "Could not remove token");
    } finally {
      setGithubTokenBusy(false);
    }
  }

  function handleFillSample() {
    setRepoUrl("backend/tests/fixtures/sample_repo");
    setCommitSha("fixture-commit-c0ffee");
  }

  if (authChecking) {
    return <div className="text-center py-20 text-slate-500">Checking your account…</div>;
  }

  if (!user) {
    return (
      <div className="max-w-md mx-auto bg-white rounded-xl border border-slate-200 p-6 md:p-8 shadow-sm space-y-5">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">{authMode === "register" ? "Create your account" : "Welcome back"}</h1>
          <p className="text-sm text-slate-600 mt-2">Sign in to keep your projects and viva sessions private to your account.</p>
        </div>
        <form onSubmit={handleAuthSubmit} className="space-y-4">
          <label className="block text-sm font-medium text-slate-700">
            Email
            <input type="email" required autoComplete="email" value={authEmail} onChange={(e) => setAuthEmail(e.target.value)} className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300" />
          </label>
          <label className="block text-sm font-medium text-slate-700">
            Password
            <input type="password" required minLength={authMode === "register" ? 10 : 1} maxLength={128} autoComplete={authMode === "register" ? "new-password" : "current-password"} value={authPassword} onChange={(e) => setAuthPassword(e.target.value)} className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300" />
            {authMode === "register" && <span className="text-xs text-slate-500">Use at least 10 characters.</span>}
          </label>
          {authError && <p role="alert" className="text-sm text-rose-700">{authError}</p>}
          <button disabled={authSubmitting} className="w-full py-2.5 rounded-lg bg-indigo-600 text-white font-semibold disabled:opacity-50">
            {authSubmitting ? "Please wait…" : authMode === "register" ? "Create account" : "Sign in"}
          </button>
        </form>
        <button type="button" onClick={() => { setAuthMode(authMode === "register" ? "login" : "register"); setAuthError(null); }} className="text-sm text-indigo-700 hover:underline">
          {authMode === "register" ? "Already have an account? Sign in" : "New to VivaPrep? Create an account"}
        </button>
      </div>
    );
  }

  return (
    <div className="max-w-3xl mx-auto space-y-8">
      <div className="text-center space-y-3">
        <div className="flex justify-end items-center gap-3 text-sm">
          <span className="text-slate-600">{user.email}</span>
          <button type="button" onClick={() => { logout(); setUser(null); setProject(null); }} className="text-indigo-700 hover:underline">Sign out</button>
        </div>
        <h1 className="text-3xl font-extrabold tracking-tight text-slate-900 sm:text-4xl">
          Prepare for Your Software Viva
        </h1>
        <p className="text-base text-slate-600 max-w-xl mx-auto">
          Link your GitHub repository and upload your project report. VivaPrep parses syntax, maps
          call graphs, and generates evidence-grounded oral exam questions.
        </p>
      </div>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="font-semibold text-slate-900">Private GitHub repository access</h2>
            <p className="text-xs text-slate-600">Optional. Use a fine-grained token limited to the selected repository with Contents: Read-only.</p>
          </div>
          {githubTokenConfigured && <span className="text-xs font-semibold text-emerald-700">Token saved</span>}
        </div>
        <form onSubmit={handleSaveGithubToken} className="flex flex-wrap gap-2">
          <input type="password" autoComplete="new-password" minLength={20} maxLength={500} required value={githubToken} onChange={(event) => setGithubToken(event.target.value)} placeholder={githubTokenConfigured ? "Enter a replacement token" : "github_pat_…"} className="min-w-0 flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm" />
          <button disabled={githubTokenBusy} className="rounded-lg bg-slate-800 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">{githubTokenConfigured ? "Replace token" : "Save token"}</button>
          {githubTokenConfigured && <button type="button" disabled={githubTokenBusy} onClick={() => void handleDeleteGithubToken()} className="rounded-lg border border-slate-300 px-4 py-2 text-sm text-slate-700 disabled:opacity-50">Remove</button>}
        </form>
        {githubTokenMessage && <p role="status" className="text-xs text-slate-600">{githubTokenMessage}</p>}
      </section>

      <div className="bg-white rounded-xl border border-slate-200 p-6 md:p-8 shadow-sm">
        <form onSubmit={handleSubmit} className="space-y-6">
          <div>
            <div className="flex justify-between items-center mb-1">
              <label htmlFor="repo-url" className="block text-sm font-semibold text-slate-700">
                GitHub Repository URL <span className="text-rose-500">*</span>
              </label>
              <button
                type="button"
                onClick={handleFillSample}
                className="text-xs text-indigo-600 hover:text-indigo-800 font-medium"
              >
                Use Local Fixture Repo
              </button>
            </div>
            <input
              id="repo-url"
              type="text"
              required
              placeholder="https://github.com/username/project-repo"
              value={repoUrl}
              onChange={(e) => setRepoUrl(e.target.value)}
              className="w-full px-4 py-2.5 rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-indigo-500 text-sm"
            />
          </div>

          <div>
            <label className="block text-sm font-semibold text-slate-700 mb-1">
              Pinned Commit SHA (Optional)
            </label>
            <input
              type="text"
              placeholder="e.g. 7b3a1d9... (defaults to HEAD)"
              value={commitSha}
              onChange={(e) => setCommitSha(e.target.value)}
              className="w-full px-4 py-2.5 rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-indigo-500 text-sm font-mono"
            />
            <p className="text-xs text-slate-500 mt-1">
              Pins questions and line numbers to an exact immutable commit.
            </p>
          </div>

          <div>
            <label className="block text-sm font-semibold text-slate-700 mb-1">
              Project Report (Optional PDF)
            </label>
            <input
              type="file"
              accept=".pdf"
              onChange={(e) => setReportFile(e.target.files?.[0] || null)}
              className="w-full text-sm text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-semibold file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100 cursor-pointer"
            />
          </div>

          {error && (
            <div className="p-4 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-sm">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading || (project !== null && project.status === "ingesting")}
            className="w-full py-3 px-4 rounded-lg bg-indigo-600 text-white font-semibold text-sm hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 disabled:opacity-50 transition shadow-sm"
          >
            {loading ? "Initializing..." : "Ingest & Index Repository"}
          </button>
        </form>
      </div>

      {/* Ingestion Progress State */}
      {project && (
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-slate-900 text-lg">{project.name}</h3>
            <span
              className={`text-xs px-2.5 py-1 rounded-full font-semibold capitalize ${
                project.status === "ready"
                  ? "bg-emerald-100 text-emerald-800"
                  : project.status === "failed"
                  ? "bg-rose-100 text-rose-800"
                  : "bg-amber-100 text-amber-800 animate-pulse"
              }`}
            >
              {project.status === "ingesting" ? "Parsing & Indexing..." : project.status}
            </span>
          </div>

          <div className="grid grid-cols-3 gap-3 text-center text-sm py-2 bg-slate-50 rounded-lg">
            <div>
              <div className="text-xl font-bold text-slate-800">{project.code_units_count}</div>
              <div className="text-xs text-slate-500">Code Units</div>
            </div>
            <div>
              <div className="text-xl font-bold text-slate-800">{project.edges_count}</div>
              <div className="text-xs text-slate-500">Call/Import Edges</div>
            </div>
            <div>
              <div className="text-xl font-bold text-slate-800">{project.report_chunks_count}</div>
              <div className="text-xs text-slate-500">Report Chunks</div>
            </div>
          </div>

          <div className="text-xs text-slate-500 font-mono truncate">
            Commit: {project.commit_sha}
          </div>

          {project.status === "ready" && (
            <button
              onClick={() => router.push(`/projects/${project.id}`)}
              className="w-full py-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-sm transition"
            >
              Proceed to Viva Setup &rarr;
            </button>
          )}
        </div>
      )}
    </div>
  );
}

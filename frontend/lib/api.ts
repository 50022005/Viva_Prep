const API_URL = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");

export interface ProjectData {
  id: string;
  name: string;
  repo_url: string;
  commit_sha: string;
  report_filename: string | null;
  status: "pending" | "ingesting" | "ready" | "failed";
  created_at: string;
  code_units_count: number;
  edges_count: number;
  report_chunks_count: number;
}

export interface ReportClaimData {
  id: string;
  claim: string;
  kind: string;
  value: string;
  status: "supported" | "contradicted" | "unverifiable";
  evidence: string[];
  commit_sha: string;
  report_section: string | null;
  report_page: number | null;
}

export interface ProjectVersionData {
  id: string;
  commit_sha: string;
  status: ProjectData["status"];
  created_at: string;
}

export interface ProjectQuestionData {
  id: string;
  session_id: string;
  category: string;
  difficulty: string;
  text: string;
  topic_id: string | null;
  evidence_unit_ids: string[];
  score: number | null;
  missed: boolean;
}

export interface ProgressData {
  project_id: string;
  answered_count: number;
  category_scores: Record<string, number>;
  category_difficulty_scores: Record<string, number>;
}

export interface RevisionPlanItemData {
  unit_id: string;
  qualified_name: string;
  file_path: string;
  reference: string;
  average_score: number;
  attempts: number;
  priority: number;
  explanation: string;
  explanation_refs: string[];
  explanation_source: "llm" | "deterministic_fallback";
}

export interface CodeUnitOptionData {
  id: string;
  name: string;
  qualified_name: string;
  kind: string;
  file_path: string;
  start_line: number;
  end_line: number;
}

export interface MutationChallengeData {
  id: string;
  question: string;
  file_path: string;
  reference: string;
  mutated_source: string;
  options: string[];
}

export interface VersionComparisonData {
  base: { project_id: string; commit_sha: string };
  newer: { project_id: string; commit_sha: string };
  unit_changes: Array<{ status: string; file_path: string; qualified_name: string; old_unit_id: string | null; new_unit_id: string | null }>;
  affected_questions: Array<{ id: string; session_id: string; text: string; category: string; difficulty: string; topic_id: string }>;
  category_score_changes: Record<string, { base: number | null; newer: number | null; delta: number | null }>;
}

export interface AuthUserData {
  id: string;
  email: string;
  created_at: string;
}

interface AuthResponse {
  access_token: string;
  token_type: "bearer";
  user: AuthUserData;
}

export interface EvidenceData {
  unit_id: string;
  file_path: string;
  qualified_name: string;
  start_line: number;
  end_line: number;
  source_snippet: string;
  commit_sha: string;
  reference_string: string;
}

export interface QuestionData {
  id: string;
  session_id: string;
  category: string;
  difficulty: string;
  text: string;
  evidence_units: EvidenceData[];
  key_points: Array<{ id?: string; statement: string }>;
}

export interface SessionData {
  id: string;
  project_id: string;
  difficulty: string;
  focus_categories: string[];
  max_questions: number;
  status: string;
  created_at: string;
  remaining_time_seconds: number | null;
  current_question: QuestionData | null;
}

export interface KeyPointMarkData {
  id?: string;
  status: string;
  quote_from_answer?: string | null;
  evidence_ref?: string | null;
}

export interface TurnData {
  turn_id: string;
  session_id: string;
  question_id: string;
  score: number;
  model_outcome: string;
  rule_outcome: string;
  key_point_marks: KeyPointMarkData[];
  feedback: { summary?: string; missed_aspects?: string[]; [key: string]: unknown };
  next_question: QuestionData | null;
  session_completed: boolean;
  needs_review: boolean;
  remaining_time_seconds: number | null;
}

export interface SessionReportData {
  session_id: string;
  project_id: string;
  overall_score: number;
  category_scores: Record<string, number>;
  difficulty_scores: Record<string, number>;
  missed_key_points: Array<{
    turn_id: string;
    question_text: string;
    key_point_id: string | null;
    statement: string;
    status: string;
    evidence_ref: string | null;
  }>;
  revision_topics: Array<{
    unit_id: string;
    name: string;
    qualified_name: string;
    file_path: string;
    reference: string;
    average_score: number;
    recommendation: string;
  }>;
  summary: string;
  time_per_question: Array<{ question_id: string; question: string; seconds: number }>;
  elapsed_seconds: number;
  time_limit_seconds: number | null;
}

export interface SessionCreateData {
  project_id: string;
  difficulty: string;
  focus_categories: string[];
  max_questions: number;
  time_limit_seconds?: number | null;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const token = typeof window === "undefined" ? null : window.localStorage.getItem("vivaprep_access_token");
  const response = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: {
      ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...init?.headers,
    },
  });
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      message = typeof body.detail === "string" ? body.detail : message;
    } catch {
      // Keep the status message when the response is not JSON.
    }
    throw new Error(message);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

async function authenticate(path: "/auth/register" | "/auth/login", email: string, password: string): Promise<AuthUserData> {
  const result = await request<AuthResponse>(path, {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  window.localStorage.setItem("vivaprep_access_token", result.access_token);
  return result.user;
}

export function register(email: string, password: string): Promise<AuthUserData> {
  return authenticate("/auth/register", email, password);
}

export function login(email: string, password: string): Promise<AuthUserData> {
  return authenticate("/auth/login", email, password);
}

export function getCurrentUser(): Promise<AuthUserData> {
  return request<AuthUserData>("/auth/me");
}

export function getGitHubTokenStatus(): Promise<{ configured: boolean }> {
  return request("/auth/github-token");
}

export function saveGitHubToken(token: string): Promise<{ configured: boolean }> {
  return request("/auth/github-token", { method: "PUT", body: JSON.stringify({ token }) });
}

export function deleteGitHubToken(): Promise<void> {
  return request("/auth/github-token", { method: "DELETE" });
}

export function logout(): void {
  if (typeof window !== "undefined") window.localStorage.removeItem("vivaprep_access_token");
}

export function createProject(form: FormData): Promise<ProjectData> {
  return request<ProjectData>("/projects", { method: "POST", body: form });
}

export function getProject(projectId: string): Promise<ProjectData> {
  return request<ProjectData>(`/projects/${encodeURIComponent(projectId)}`);
}

export function getProjectVersions(projectId: string): Promise<{ versions: ProjectVersionData[] }> {
  return request(`/projects/${encodeURIComponent(projectId)}/versions`);
}

export function reindexProject(projectId: string, commitSha: string): Promise<ProjectData> {
  return request(`/projects/${encodeURIComponent(projectId)}/reindex`, {
    method: "POST",
    body: JSON.stringify({ commit_sha: commitSha }),
  });
}

export function getProjectQuestionBank(projectId: string, missed = false, category = "", unitId = ""): Promise<{ questions: ProjectQuestionData[] }> {
  const params = new URLSearchParams();
  if (missed) params.set("missed", "true");
  if (category) params.set("category", category);
  if (unitId) params.set("unit_id", unitId);
  const query = params.size ? `?${params.toString()}` : "";
  return request(`/projects/${encodeURIComponent(projectId)}/question-bank${query}`);
}

export function getProjectProgress(projectId: string): Promise<ProgressData> {
  return request(`/projects/${encodeURIComponent(projectId)}/progress`);
}

export function getRevisionPlan(projectId: string): Promise<{ items: RevisionPlanItemData[] }> {
  return request(`/projects/${encodeURIComponent(projectId)}/revision-plan`);
}

export function getProjectUnits(projectId: string): Promise<{ units: CodeUnitOptionData[] }> {
  return request(`/projects/${encodeURIComponent(projectId)}/units`);
}

export function createExplainSession(projectId: string, unitId: string, difficulty: string): Promise<SessionData> {
  return request(`/projects/${encodeURIComponent(projectId)}/units/explain-session`, {
    method: "POST",
    body: JSON.stringify({ unit_id: unitId, difficulty }),
  });
}

export function createMutationChallenge(projectId: string, unitId: string): Promise<MutationChallengeData> {
  return request(`/projects/${encodeURIComponent(projectId)}/units/${encodeURIComponent(unitId)}/mutation`, { method: "POST" });
}

export function answerMutationChallenge(projectId: string, challengeId: string, answer: string): Promise<{ correct: boolean; explanation: string; reference: string | null }> {
  return request(`/projects/${encodeURIComponent(projectId)}/mutation/${encodeURIComponent(challengeId)}/answer`, {
    method: "POST", body: JSON.stringify({ answer }),
  });
}

export function compareProjectVersions(projectId: string, baseProjectId: string): Promise<VersionComparisonData> {
  return request(`/projects/${encodeURIComponent(projectId)}/compare/${encodeURIComponent(baseProjectId)}`);
}

export function reaskChangedQuestion(projectId: string, questionId: string): Promise<SessionData> {
  return request(`/projects/${encodeURIComponent(projectId)}/reask/${encodeURIComponent(questionId)}`, { method: "POST" });
}

export function getReportClaims(projectId: string): Promise<{ claims: ReportClaimData[] }> {
  return request(`/projects/${encodeURIComponent(projectId)}/claims`);
}

export function analyzeReport(projectId: string): Promise<{ claims: ReportClaimData[] }> {
  return request(`/projects/${encodeURIComponent(projectId)}/analyze-report`, { method: "POST" });
}

export function createSession(payload: SessionCreateData): Promise<SessionData> {
  return request<SessionData>("/sessions", { method: "POST", body: JSON.stringify(payload) });
}

export function getSession(sessionId: string): Promise<SessionData> {
  return request<SessionData>(`/sessions/${encodeURIComponent(sessionId)}`);
}

export function submitAnswer(sessionId: string, answerText: string): Promise<TurnData> {
  return request<TurnData>(`/sessions/${encodeURIComponent(sessionId)}/answer`, {
    method: "POST",
    body: JSON.stringify({ answer_text: answerText }),
  });
}

export function flagFeedback(sessionId: string, turnId: string, reason = "Student flagged this feedback"): Promise<{ id: string; status: string }> {
  return request(`/sessions/${encodeURIComponent(sessionId)}/turns/${encodeURIComponent(turnId)}/flag`, {
    method: "POST",
    body: JSON.stringify({ reason }),
  });
}

export function getSessionReport(sessionId: string): Promise<SessionReportData> {
  return request<SessionReportData>(`/sessions/${encodeURIComponent(sessionId)}/report`);
}

export function getResultsSummary(): Promise<Record<string, unknown>> {
  return request<Record<string, unknown>>("/results/summary");
}

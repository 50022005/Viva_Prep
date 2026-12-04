"use client";

import React, { useState, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { flagFeedback, getSession, submitAnswer, SessionData, TurnData, QuestionData } from "../../../lib/api";

export default function VivaChatPage() {
  const params = useParams();
  const router = useRouter();
  const sessionId = params.id as string;

  const [session, setSession] = useState<SessionData | null>(null);
  const [remainingTime, setRemainingTime] = useState<number | null>(null);
  const [currentQuestion, setCurrentQuestion] = useState<QuestionData | null>(null);
  const [turns, setTurns] = useState<{ turn: TurnData; answerText: string }[]>([]);

  const [answerText, setAnswerText] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showEvidence, setShowEvidence] = useState(false);
  const [flaggedTurns, setFlaggedTurns] = useState<Set<string>>(new Set());

  useEffect(() => {
    async function load() {
      try {
        const sess = await getSession(sessionId);
        setSession(sess);
        setRemainingTime(sess.remaining_time_seconds);
        setCurrentQuestion(sess.current_question);
      } catch (err: any) {
        setError(err.message || "Failed to load viva session");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [sessionId]);

  useEffect(() => {
    if (remainingTime === null || remainingTime <= 0 || session?.status !== "in_progress") return;
    const timer = window.setInterval(() => {
      setRemainingTime((value) => (value === null ? null : Math.max(0, value - 1)));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [remainingTime, session?.status]);

  useEffect(() => {
    if (remainingTime !== 0 || session?.status !== "in_progress") return;
    getSession(sessionId).then((latest) => {
      setSession(latest);
      setRemainingTime(latest.remaining_time_seconds);
    }).catch((err: unknown) => setError(err instanceof Error ? err.message : "Could not refresh timed session status"));
  }, [remainingTime, session?.status, sessionId]);

  async function handleAnswerSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!answerText.trim() || submitting) return;

    setSubmitting(true);
    setError(null);
    const submittedAnswer = answerText.trim();

    try {
      const turn = await submitAnswer(sessionId, submittedAnswer);
      setRemainingTime(turn.remaining_time_seconds);
      setTurns((prev) => [...prev, { turn, answerText: submittedAnswer }]);
      setAnswerText("");

      if (turn.session_completed) {
        if (session) {
          setSession({ ...session, status: "completed", remaining_time_seconds: turn.remaining_time_seconds });
        }
        setCurrentQuestion(null);
      } else if (turn.next_question) {
        setCurrentQuestion(turn.next_question);
      }
    } catch (err: any) {
      setError(err.message || "Failed to submit viva answer");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleFlag(turnId: string) {
    setError(null);
    try {
      await flagFeedback(sessionId, turnId);
      setFlaggedTurns((previous) => new Set(previous).add(turnId));
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not flag this feedback");
    }
  }

  if (loading) {
    return (
      <div className="text-center py-20 text-slate-500">
        <div className="w-8 h-8 border-4 border-indigo-600 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
        Connecting to viva examiner...
      </div>
    );
  }

  if (!session) {
    return <div className="text-center py-20 text-rose-600">Session not found.</div>;
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Session Header */}
      <div className="flex justify-between items-center bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
        <div>
          <span className="text-xs text-slate-400 font-mono">Viva Session</span>
          <h2 className="text-sm font-bold text-slate-800 truncate max-w-xs">{session.id}</h2>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-xs px-2.5 py-1 rounded-full bg-indigo-50 text-indigo-700 font-semibold capitalize border border-indigo-200">
            {session.difficulty}
          </span>
          {remainingTime !== null && <span aria-live="polite" className={`text-sm font-bold tabular-nums ${remainingTime <= 60 ? "text-rose-700" : "text-slate-700"}`}>
            {Math.floor(remainingTime / 60).toString().padStart(2, "0")}:{(remainingTime % 60).toString().padStart(2, "0")}
          </span>}
          <span
            className={`text-xs px-2.5 py-1 rounded-full font-semibold capitalize ${
              session.status === "completed"
                ? "bg-slate-100 text-slate-700"
                : "bg-emerald-100 text-emerald-800"
            }`}
          >
            {session.status.replace("_", " ")}
          </span>
        </div>
      </div>

      {/* Completed State Banner */}
      {(session.status === "completed" || session.status === "timed_out") && (
        <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-6 text-center space-y-3">
          <div className="w-12 h-12 bg-emerald-600 text-white rounded-full flex items-center justify-center mx-auto text-xl font-bold">
            &check;
          </div>
          <h3 className="text-lg font-bold text-emerald-900">{session.status === "timed_out" ? "Mock viva time expired" : "Viva Examination Complete"}</h3>
          <p className="text-sm text-emerald-700 max-w-md mx-auto">
            You have answered all topics for this session. Your score, key-point breakdown, and
            targeted revision recommendations are ready.
          </p>
          <Link
            href={`/sessions/${session.id}/report`}
            className="inline-block mt-2 px-6 py-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-sm transition shadow-sm"
          >
            View Full Session Report &rarr;
          </Link>
        </div>
      )}

      {/* Previous Turns History */}
      {turns.map((t, idx) => (
        <div key={t.turn.turn_id || idx} className="space-y-4">
          {/* Student Answer Bubble */}
          <div className="flex justify-end">
            <div className="bg-indigo-600 text-white rounded-2xl rounded-tr-none px-5 py-3 max-w-2xl text-sm shadow-sm">
              <div className="text-xs opacity-75 font-semibold mb-1">Your Answer</div>
              <p className="whitespace-pre-wrap">{t.answerText}</p>
            </div>
          </div>

          {/* Examiner Assessment Feedback Bubble */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
            <div className="flex justify-between items-center border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <span className="w-6 h-6 rounded bg-slate-800 text-white flex items-center justify-center text-xs font-bold">
                  AI
                </span>
                <span className="font-bold text-xs text-slate-800">Viva Examiner Assessment</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-xs font-bold px-2 py-0.5 rounded bg-slate-100 text-slate-700">
                  {Math.round(t.turn.score * 100)}%
                </span>
                <span className="text-xs font-semibold px-2 py-0.5 rounded capitalize bg-indigo-50 text-indigo-700 border border-indigo-200">
                  {t.turn.rule_outcome.replace("_", " ")}
                </span>
              </div>
            </div>

            {t.turn.feedback?.summary && (
              <p className="text-sm text-slate-800">{t.turn.feedback.summary}</p>
            )}
            {t.turn.needs_review && <p className="rounded bg-amber-50 px-3 py-2 text-xs text-amber-900">This assessment needs human review and is not a reliable score.</p>}
            <button type="button" disabled={flaggedTurns.has(t.turn.turn_id)} onClick={() => void handleFlag(t.turn.turn_id)}
              className="text-xs font-medium text-indigo-700 underline disabled:text-slate-400 disabled:no-underline">
              {flaggedTurns.has(t.turn.turn_id) ? "Flag sent for review" : "Flag this feedback"}
            </button>

            {/* Key Point Marks */}
            {t.turn.key_point_marks && t.turn.key_point_marks.length > 0 && (
              <div className="space-y-1.5 pt-2">
                <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
                  Rubric Key Points Evaluated:
                </div>
                {t.turn.key_point_marks.map((kp, kIdx) => (
                  <div
                    key={kp.id || kIdx}
                    className="flex items-start gap-2 text-xs p-2 rounded bg-slate-50 border border-slate-150"
                  >
                    <span
                      className={`font-bold px-1.5 py-0.5 rounded text-[10px] uppercase ${
                        kp.status === "covered"
                          ? "bg-emerald-100 text-emerald-800"
                          : kp.status === "partial"
                          ? "bg-amber-100 text-amber-800"
                          : kp.status === "contradicted"
                          ? "bg-purple-100 text-purple-800"
                          : "bg-rose-100 text-rose-800"
                      }`}
                    >
                      {kp.status}
                    </span>
                    <div className="flex-1">
                      {kp.quote_from_answer && (
                        <div className="text-slate-600 italic">
                          &ldquo;{kp.quote_from_answer}&rdquo;
                        </div>
                      )}
                      {kp.evidence_ref && (
                        <div className="text-[11px] font-mono text-indigo-600 mt-0.5">
                          Evidence: {kp.evidence_ref}
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      ))}

      {/* Current Active Question Card */}
      {currentQuestion && session.status === "in_progress" && remainingTime !== 0 && (
        <div className="bg-white rounded-xl border border-indigo-200 shadow-sm p-6 space-y-4">
          <div className="flex justify-between items-center">
            <span className="text-xs font-bold uppercase tracking-wider px-2.5 py-1 rounded bg-indigo-50 text-indigo-700 border border-indigo-200">
              {currentQuestion.category.replace("_", " ")}
            </span>
            <span className="text-xs font-semibold text-slate-500 capitalize">
              Difficulty: {currentQuestion.difficulty}
            </span>
          </div>

          <h3 className="text-lg font-bold text-slate-900 leading-snug">
            {currentQuestion.text}
          </h3>

          {/* Expandable Grounded Evidence Snippet */}
          {currentQuestion.evidence_units && currentQuestion.evidence_units.length > 0 && (
            <div className="border border-slate-200 rounded-lg overflow-hidden">
              <button
                type="button"
                onClick={() => setShowEvidence(!showEvidence)}
                className="w-full px-4 py-2 bg-slate-50 text-left text-xs font-semibold text-slate-700 flex justify-between items-center hover:bg-slate-100 transition"
              >
                <span>
                  &bull; Grounded Evidence ({currentQuestion.evidence_units.length} unit
                  {currentQuestion.evidence_units.length > 1 ? "s" : ""})
                </span>
                <span className="text-indigo-600">{showEvidence ? "Hide" : "Show Code"}</span>
              </button>

              {showEvidence && (
                <div className="p-4 bg-slate-900 text-slate-100 text-xs font-mono overflow-x-auto space-y-3">
                  {currentQuestion.evidence_units.map((u) => (
                    <div key={u.unit_id} className="space-y-1">
                      <div className="text-indigo-300 font-bold">{u.reference_string}</div>
                      <pre className="p-2 bg-slate-950 rounded text-slate-300">
                        {u.source_snippet}
                      </pre>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Answer Form */}
          <form onSubmit={handleAnswerSubmit} className="space-y-3 pt-2">
            <div>
              <div className="flex justify-between text-xs text-slate-500 mb-1">
                <label className="font-semibold text-slate-700">Your Technical Response</label>
                <span>{answerText.length} / 4000 chars</span>
              </div>
              <textarea
                required
                rows={5}
                maxLength={4000}
                placeholder="Explain the implementation logic, handling of parameters, edge cases, and architectural choices..."
                value={answerText}
                onChange={(e) => setAnswerText(e.target.value)}
                className="w-full p-3 rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-indigo-500 text-sm leading-relaxed"
              />
            </div>

            {error && (
              <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs">
                {error}
              </div>
            )}

            <div className="flex justify-end">
              <button
                type="submit"
                disabled={submitting || !answerText.trim()}
                className="py-2.5 px-6 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-sm transition shadow-sm disabled:opacity-50"
              >
                {submitting ? "Assessing Answer..." : "Submit Viva Answer"}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}

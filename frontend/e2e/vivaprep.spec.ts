import { expect, test, type Route } from "@playwright/test";

const corsHeaders = {
  "Access-Control-Allow-Origin": "http://127.0.0.1:3000",
  "Access-Control-Allow-Headers": "Authorization, Content-Type",
  "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
};

async function reply(route: Route, body: unknown, status = 200) {
  await route.fulfill({
    status,
    contentType: "application/json",
    headers: corsHeaders,
    body: JSON.stringify(body),
  });
}

test("registration and repository validation show useful feedback", async ({ page }) => {
  await page.route((url) => url.port === "8000", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    if (request.method() === "OPTIONS") {
      await route.fulfill({ status: 204, headers: corsHeaders });
    } else if (path === "/auth/register") {
      await reply(route, {
        access_token: "browser-test-token",
        token_type: "bearer",
        user: { id: "user-1", email: "student@example.com", created_at: "2026-12-04T00:00:00Z" },
      }, 201);
    } else if (path === "/auth/github-token") {
      await reply(route, { configured: false });
    } else if (path === "/projects") {
      await reply(route, { detail: "Repository must be a public HTTPS GitHub URL" }, 422);
    } else {
      await reply(route, { detail: "Unexpected API request" }, 404);
    }
  });

  await page.goto("/");
  await page.getByLabel("Email").fill("student@example.com");
  await page.getByLabel("Password").fill("long-test-password");
  await page.getByRole("button", { name: "Create account" }).click();

  await expect(page.getByText("Prepare for Your Software Viva")).toBeVisible();
  await page.getByLabel(/GitHub Repository URL/).fill("https://example.org/not-github");
  await page.getByRole("button", { name: "Ingest & Index Repository" }).click();
  await expect(page.getByText("Repository must be a public HTTPS GitHub URL")).toBeVisible();
});

test("project dashboard renders revision evidence and supports mutation practice", async ({ page }) => {
  await page.addInitScript(() => {
    window.localStorage.setItem("vivaprep_access_token", "browser-test-token");
  });
  const project = {
    id: "project-1",
    name: "sample-project",
    repo_url: "https://github.com/example/sample-project",
    commit_sha: "a".repeat(40),
    report_filename: null,
    status: "ready",
    created_at: "2026-12-04T00:00:00Z",
    code_units_count: 1,
    edges_count: 0,
    report_chunks_count: 0,
  };
  await page.route((url) => url.port === "8000", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    if (request.method() === "OPTIONS") {
      await route.fulfill({ status: 204, headers: corsHeaders });
    } else if (path === "/auth/me") {
      await reply(route, { id: "user-1", email: "student@example.com", created_at: project.created_at });
    } else if (path === "/auth/github-token") {
      await reply(route, { configured: false });
    } else if (path === "/projects/project-1") {
      await reply(route, project);
    } else if (path === "/projects/project-1/versions") {
      await reply(route, { versions: [{ id: "project-1", commit_sha: project.commit_sha, status: "ready", created_at: project.created_at }] });
    } else if (path === "/projects/project-1/question-bank") {
      await reply(route, { questions: [] });
    } else if (path === "/projects/project-1/progress") {
      await reply(route, { project_id: "project-1", answered_count: 0, category_scores: {}, category_difficulty_scores: {} });
    } else if (path === "/projects/project-1/revision-plan") {
      await reply(route, {
        items: [{
          unit_id: "unit-1",
          qualified_name: "src.core.compute",
          file_path: "src/core.py",
          reference: "src/core.py:1-4 @ aaaaaaa",
          average_score: 0.25,
          attempts: 2,
          priority: 0.75,
          explanation: "Prioritize this function based on the recorded scores.",
          explanation_refs: ["src/core.py:1-4 @ aaaaaaa"],
          explanation_source: "llm",
        }],
      });
    } else if (path === "/projects/project-1/units") {
      await reply(route, {
        units: [{
          id: "unit-1",
          name: "compute",
          qualified_name: "src.core.compute",
          kind: "function",
          file_path: "src/core.py",
          start_line: 1,
          end_line: 4,
        }],
      });
    } else if (path === "/projects/project-1/claims") {
      await reply(route, { claims: [] });
    } else if (path === "/projects/project-1/units/unit-1/mutation" && request.method() === "POST") {
      await reply(route, {
        id: "challenge-1",
        question: "Identify the mutation.",
        file_path: "src/core.py",
        reference: "src/core.py:1-4 @ aaaaaaa",
        mutated_source: "def compute(x): return x - 1",
        options: ["comparison_operator", "range_bound", "argument_order", "input_guard"],
      });
    } else if (path === "/projects/project-1/mutation/challenge-1/answer" && request.method() === "POST") {
      await reply(route, {
        correct: true,
        explanation: "Comparison operator mutation applied to src.core.compute.",
        reference: "src/core.py:1-4",
      });
    } else {
      await reply(route, { detail: "Unexpected API request" }, 404);
    }
  });

  await page.goto("/projects/project-1");
  await expect(page.getByRole("heading", { name: "sample-project" })).toBeVisible();
  await expect(page.getByText("Prioritize this function based on the recorded scores.")).toBeVisible();
  await expect(page.getByText("src/core.py:1-4 @ aaaaaaa", { exact: false }).first()).toBeVisible();
  await page.getByRole("button", { name: "Create mutation question" }).click();
  await expect(page.getByText("Identify the mutation.")).toBeVisible();
  await page.getByRole("button", { name: "comparison operator" }).click();
  await expect(page.getByText(/Correct\. Comparison operator mutation/)).toBeVisible();
});

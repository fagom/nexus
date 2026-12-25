import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

// ----------------------------------------------------------------- fetch ---

export class ApiError extends Error {
  constructor(public status: number, message: string, public body: Record<string, unknown> = {}) {
    super(message);
  }
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  const body = await res.json().catch(() => ({}));
  if (res.status === 401 && !path.startsWith("/auth/")) {
    window.dispatchEvent(new Event("nexus:signed-out"));
  }
  if (!res.ok) {
    const detail = Array.isArray(body.detail) ? (body.detail[0]?.msg as string) : (body.detail as string);
    throw new ApiError(res.status, (body.error as string) ?? detail ?? `Request failed (${res.status})`, body);
  }
  return body as T;
}

const post = <T,>(path: string, body?: unknown, method = "POST") =>
  request<T>(path, { method, body: body === undefined ? undefined : JSON.stringify(body) });

// ----------------------------------------------------------------- types ---

export type Level = "beginner" | "intermediate" | "advanced" | "staff";
export type Chapter = "setup" | "problem" | "technique" | "solution" | "tradeoff" | "insight" | "recap";

export type Tag = { text: string; tone: "red" | "green" | "amber" | "blue" | "violet" | "slate" };
export type Entity = {
  kind: string; x: number; y: number; label?: string | null; sub?: string | null; color?: string | null;
  tags: Tag[]; state: "normal" | "hot" | "dead" | "faded" | "new"; load?: number | null; count?: number | null;
  w?: number | null; h?: number | null; lines: string[];
};
export type Link = { from: string; to: string; label?: string | null; style: "solid" | "dashed" | "faint"; via: [number, number][]; both: boolean };
export type Flow = { route: string[]; kind: "req" | "res" | "ping" | "err" | "data"; bounce: boolean; rate: number; count: number };
export type Scene = { entities: Record<string, Entity>; links: Record<string, Link>; flows: Flow[] };

export type VizTone = "active" | "done" | "found" | "bad" | "dim" | "blue" | "amber" | "violet";
export type Cell = number | string | boolean | null;
type VizBase = { title?: string | null };
export type ArrayViz = VizBase & {
  type: "array"; values: Cell[]; pointers: Record<string, number>; window?: [number, number] | null;
  tones: Record<string, VizTone>; notes: Record<string, string>; index: boolean;
};
export type GridViz = VizBase & { type: "grid"; cells: Cell[][]; tones: Record<string, VizTone>; pointers: Record<string, [number, number]> };
export type TreeViz = VizBase & { type: "tree"; values: Cell[]; tones: Record<string, VizTone>; notes: Record<string, string> };
export type GraphViz = VizBase & {
  type: "graph"; nodes: Record<string, { x: number; y: number; label?: string | null }>;
  edges: { from: string; to: string; w?: number | string | null; tone?: VizTone | null }[];
  directed: boolean; tones: Record<string, VizTone>; notes: Record<string, string>;
};
export type ListViz = VizBase & {
  type: "list"; values: Cell[]; next?: (number | null)[] | null; pointers: Record<string, number | null>; tones: Record<string, VizTone>;
};
export type LinesViz = VizBase & { type: "lines"; values: Cell[]; pointers: Record<string, number>; tones: Record<string, VizTone> };
export type SeqViz = VizBase & { type: "stack" | "queue"; items: Cell[]; tones: Record<string, VizTone> };
export type MapViz = VizBase & { type: "map"; entries: [Cell, Cell | Cell[]][]; tones: Record<string, VizTone> };
export type TableViz = VizBase & {
  type: "table"; rows: string[]; cols: string[]; cells: Cell[][]; current?: [number, number] | null;
  deps: [number, number][]; tones: Record<string, VizTone>;
};
export type VizPanel = ArrayViz | GridViz | TreeViz | GraphViz | ListViz | LinesViz | SeqViz | MapViz | TableViz;

export type Step = {
  short: string; chapter: Chapter; title: string; body: string[];
  callout?: { kind: "tip" | "insight" | "warning" | "interview" | "staff"; text: string } | null;
  changes: string[]; metrics: Record<string, number | string | null>; scene: Scene; viz: VizPanel[];
};
export type CodeSample = { title: string; note?: string | null; stdin: string; python?: string | null; go?: string | null; java?: string | null };
export type Video = { youtube_id: string; title: string; channel: string; start?: number | null; why?: string | null };
export type QA = { q: string; a: string; level: Level };
export type LessonBody = {
  title: string; level: Level; minutes: number; summary: string;
  goals: { text: string; step: number }[]; metrics: { id: string; label: string; unit: string }[];
  steps: Step[]; code: CodeSample[]; videos: Video[]; further_reading: { title: string; url: string; source?: string | null }[];
  interview: QA[]; key_points: string[]; prerequisites: string[];
  explanation: string; diagram?: Scene | null; practice: string[];
  article: Block[]; references: Reference[]; deeper: Deeper[];
};
/** An in-depth lesson under a reading lesson. */
export type Deeper = Pick<LessonBody, "title" | "metrics" | "steps" | "explanation" | "code"> & { id: string; diagram?: Scene | null };

// A reading lesson is a list of blocks; services/api/nexus/article.py defines and checks them.
export type Reference = { kind: "docs" | "article" | "video" | "paper" | "course" | "code"; title: string; url: string; source: string; minutes?: number | null; why: string };
export type Question = { q: string; options: string[]; answer: number | number[]; why: string };
export type Block =
  | { type: "prose"; text: string }
  | { type: "quiz"; title: string; questions: Question[] }
  | { type: "video"; youtube_id: string; title: string; channel: string; minutes: number; start?: number | null; why: string }
  | { type: "read"; title: string; url: string; source: string; minutes?: number | null; why: string }
  | { type: "note"; kind: "tip" | "insight" | "warning" | "example" | "definition"; title?: string | null; text: string }
  | { type: "slides"; title: string; frames: { title: string; text: string; scene?: Scene | null; viz?: VizPanel[] }[] }
  | { type: "diagram"; title: string; caption?: string | null; scene: Scene }
  | { type: "compare"; title?: string | null; tabs: { label: string; text: string }[] }
  | { type: "cards"; title: string; items: { front: string; back: string }[] }
  | { type: "think"; prompt: string; answer: string }
  | { type: "order"; prompt: string; items: string[]; why: string }
  | { type: "sort"; prompt: string; buckets: string[]; items: { text: string; into: string; why: string }[] }
  | { type: "bars"; title: string; unit: string; caption?: string | null; items: { label: string; value: number; note?: string | null }[] };
export type Course = { tagline: string; audience: string[]; outcomes: string[]; before: string[]; updated: string };

export type Progress = { status: "started" | "completed"; step: number; confidence: number | null; completed_at?: string | null };

export type LessonRow = {
  id: string; module_id: string; slug: string; title: string; summary: string; level: Level; minutes: number;
  status: "stub" | "ready"; progress: Progress["status"] | null; step: number | null; confidence: number | null; bookmarked: boolean;
};
export type ModuleRow = { id: string; track_id: string; slug: string; num: string; title: string; summary: string; color: string; level: Level; lessons: LessonRow[] };
export type Track = { id: string; title: string; summary: string; course: Course | null; modules: ModuleRow[] };

export type Lesson = {
  id: string; module_id: string; slug: string; title: string; summary: string; level: Level; minutes: number; status: "stub" | "ready";
  body: LessonBody; module_title: string; module_num: string; module_color: string; track_id: string; track_title: string; course: boolean;
  progress: Progress | null; bookmarked: boolean; notes: Note[]; interview_prompts: { id: string; title: string; level: string }[];
  prev: { id: string; title: string } | null; next: { id: string; title: string } | null; position: number; of: number;
};

export type Note = { id: string; body: string; lesson_id?: string | null; lesson_title?: string | null; created_at: string; updated_at: string };

export type Language = { id: string; label: string; monaco: string; starter: string; file: string; timeout_s: number; judge: boolean; playground: boolean };
export type RunResult = { stdout: string; stderr: string; exit_code: number | null; ms: number; timed_out: boolean; truncated: boolean; error: string | null };
export type Snippet = { id: string; title: string; language: string; code: string; stdin: string; created_at: string; updated_at: string };

export type Difficulty = "easy" | "medium" | "hard";
export type ProblemRow = { slug: string; title: string; difficulty: Difficulty; topics: string[]; status: "solved" | "attempted" | "todo"; attempts: number; last_at: string | null };
export type ProblemList = { id: string; title: string; summary: string; slugs: string[] };
export type TestCase = { args: unknown; ops?: string[]; expected: unknown };
export type Problem = {
  slug: string; title: string; difficulty: Difficulty; topics: string[]; statement: string; hidden_count: number;
  tests: TestCase[];
  body: {
    signature: Record<string, unknown>; compare: string; examples: { input: string; output: string; explanation?: string }[];
    constraints: string[]; hints: string[]; editorial: string; complexity: string; starters: Record<string, string>; timeout_s: number | null;
  };
  last: { language: string; code: string } | null; prev: { slug: string; title: string } | null; next: { slug: string; title: string } | null;
};
export type Verdict = "accepted" | "wrong_answer" | "runtime_error" | "time_limit" | "compile_error" | "internal_error";
export type TestOutcome = { index: number; passed: boolean; hidden: boolean; ms: number | null; got?: unknown; expected?: unknown; input?: unknown; error?: string | null };
export type Judgement = { verdict: Verdict; passed: number; total: number; ms: number | null; tests: TestOutcome[]; stdout: string; stderr: string; message: string; id?: string | null };
export type SubmissionRow = { id: string; problem: string; title: string; difficulty: Difficulty; language: string; verdict: Verdict; passed: number; total: number; ms: number | null; created_at: string; reviewed: boolean };
export type CodeReview = { summary: string; time_complexity: string; space_complexity: string; is_optimal: boolean; issues: string[]; suggestions: string[]; interview_tips: string[]; provider?: string; model?: string };
export type Submission = SubmissionRow & { code: string; detail: { first_failure?: TestOutcome; message?: string; stderr?: string }; review: CodeReview | null };

export type PathRow = { id: string; title: string; level: string; summary: string; expectations: string[]; total: number; done: number };
export type PathItem = {
  position: number; week: number | null; kind: "lesson" | "problem" | "milestone"; ref_id: string; note: string | null; title: string;
  minutes: number | null; level: Level | null; lesson_status: "stub" | "ready" | null; difficulty: Difficulty | null; module_title: string | null;
  track_id: string | null; progress: "started" | "completed" | null;
};
export type PathDetail = Omit<PathRow, "total" | "done"> & { items: PathItem[] };

export type AISettings = {
  provider: "anthropic" | "openai"; model: string; ready: boolean;
  providers: Record<string, { label: string; models: string[]; has_key: boolean; env: string }>;
};
export type InterviewPrompt = { id: string; kind: "system-design" | "ai-system-design"; title: string; level: string; lesson_id: string | null; prompt: string; best: number | null; attempts: number };
export type DimensionScore = { id: string; score: number; evidence: string[]; missing: string[] };
export type Grade = {
  dimensions: DimensionScore[]; level: string; hire_signal: string; strengths: string[]; improvements: string[]; summary: string; model_answer: string;
};
export type InterviewSession = {
  id: string; prompt_id: string; title: string; kind: string; level: string; status: "active" | "graded" | "abandoned";
  transcript: { role: "candidate" | "interviewer"; text: string }[]; answer: string; grade: Grade | null; score: number | null;
  provider: string | null; model: string | null; created_at: string;
  prompt: { prompt: string; rubric: { id: string; title: string }[]; reference_answer?: string };
};
export type SessionRow = { id: string; prompt_id: string; title: string; kind: string; status: string; score: number | null; provider: string | null; model: string | null; level: string | null; created_at: string };
export type AnswerCheck = { verdict: "correct" | "partially_correct" | "incorrect"; score: number; feedback: string; missing: string[]; better_answer: string };

export type PlanPhase = { title: string; weeks: number; focus: string; modules: string[]; problem_lists: string[]; problem_topics: string[]; difficulties: Difficulty[]; problems_per_week: number; mocks_per_week: number; interviews: string[] };
export type PlanTemplate = { id: string; title: string; weeks: number; level: string; summary: string; body: { phases: PlanPhase[] } };
export type PlanSettings = { start: string; weeks: number; minutes: Record<string, number>; tracks: string[]; skip_modules: string[]; skim_modules: string[]; reviews: boolean; fit?: boolean; labs?: boolean; problems_per_week?: number };
export type PlanSummary = { items: number; budget_minutes: number; planned_minutes: number; overflow_items: number; overflow_minutes: number; fits: boolean; advice: string | null; trimmed?: Trim | null };
export type Trim = { review_rounds: number; problems: [number, number]; mocks: [number, number]; skimmed: string[]; dropped: string[]; weeks_needed: number | null; labs?: [number, number] };
export type PlanItem = { id: string; day: string; position: number; kind: "lesson" | "lab" | "problem" | "review" | "mock" | "milestone"; ref_id: string; title: string; minutes: number; phase: number; status: "todo" | "done" | "skipped"; meta: Record<string, unknown> };
export type ActivePlan = {
  id: string; title: string; template_id: string | null; template_title: string | null; start_date: string; end_date: string | null; open: boolean; projected_end: string | null; settings: PlanSettings;
  stats: { total: number; done: number; overdue: number; minutes: number; done_minutes: number; due_minutes: number };
  burn: { day: string; planned: number; done: number }[];
  phase: { index: number; title: string; focus: string; week_from: number; week_to: number } | null; phases: PlanPhase[]; week: number;
};

export type Summary = {
  tracks: { id: string; title: string; lessons: number; ready: number; completed: number }[];
  recent: { id: string; title: string; status: string; step: number; updated_at: string; module_title: string }[];
  problems: { total: number; solved: number; attempted: number };
  by_difficulty: { difficulty: Difficulty; total: number; solved: number }[];
  topics: { topic: string; total: number; solved: number }[];
  streak: number; active_days: string[];
  interviews: { id: string; prompt_id: string; title: string; score: number | null; status: string; created_at: string }[];
};

// ------------------------------------------------------------------ learn ---

export const useTracks = () => useQuery({ queryKey: ["tracks"], queryFn: () => request<Track[]>("/tracks"), staleTime: 60_000 });
/** Ids of the lessons that have an animation, from the list the build writes. */
export const useAnimations = () => useQuery({
  queryKey: ["animations"], staleTime: Infinity,
  queryFn: async () => {
    const res = await fetch("/anim/index.json");
    return res.ok && res.headers.get("content-type")?.includes("json") ? ((await res.json()) as string[]) : [];
  },
});
export const useLesson = (id: string) => useQuery({ queryKey: ["lesson", id], queryFn: () => request<Lesson>(`/lessons/${id}`) });
export const useSummary = () => useQuery({ queryKey: ["summary"], queryFn: () => request<Summary>("/summary") });

export function useSaveProgress(lessonId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (b: { step?: number; status?: "started" | "completed"; confidence?: number }) => post(`/progress/${lessonId}`, b, "PUT"),
    onSuccess: (_d, b) => {
      if (b.status || b.confidence) {
        void qc.invalidateQueries({ queryKey: ["lesson", lessonId] });
        void qc.invalidateQueries({ queryKey: ["tracks"] });
        void qc.invalidateQueries({ queryKey: ["summary"] });
        void qc.invalidateQueries({ queryKey: ["plan"] });
        void qc.invalidateQueries({ queryKey: ["today"] });
        void qc.invalidateQueries({ queryKey: ["paths"] });
      }
    },
  });
}

export function useBookmark(lessonId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (on: boolean) => post(`/bookmarks/${lessonId}?on=${on}`, undefined, "PUT"),
    onSuccess: () => { void qc.invalidateQueries({ queryKey: ["lesson", lessonId] }); void qc.invalidateQueries({ queryKey: ["tracks"] }); },
  });
}

export const useNotes = () => useQuery({ queryKey: ["notes"], queryFn: () => request<Note[]>("/notes") });
export function useNoteMutations() {
  const qc = useQueryClient();
  const done = () => { void qc.invalidateQueries({ queryKey: ["notes"] }); void qc.invalidateQueries({ queryKey: ["lesson"] }); };
  return {
    add: useMutation({ mutationFn: (b: { body: string; lesson_id?: string | null }) => post<Note>("/notes", b), onSuccess: done }),
    edit: useMutation({ mutationFn: (b: { id: string; body: string }) => post(`/notes/${b.id}`, { body: b.body }, "PUT"), onSuccess: done }),
    remove: useMutation({ mutationFn: (id: string) => post(`/notes/${id}`, undefined, "DELETE"), onSuccess: done }),
  };
}

export const usePaths = () => useQuery({ queryKey: ["paths"], queryFn: () => request<PathRow[]>("/paths") });
export const usePath = (id: string) => useQuery({ queryKey: ["paths", id], queryFn: () => request<PathDetail>(`/paths/${id}`) });

// ------------------------------------------------------------------- code ---

export const useLanguages = () => useQuery({ queryKey: ["languages"], queryFn: () => request<Language[]>("/languages"), staleTime: Infinity });
export const useRuntimes = () => useQuery({ queryKey: ["runtimes"], queryFn: () => request<{ docker: boolean; images: Record<string, boolean> }>("/runtimes"), staleTime: 30_000 });
export const useRun = () => useMutation({ mutationFn: (b: { language: string; code: string; stdin: string; source?: string }) => post<RunResult>("/run", b) });

export const useSnippets = () => useQuery({ queryKey: ["snippets"], queryFn: () => request<Snippet[]>("/snippets") });
export function useSnippetMutations() {
  const qc = useQueryClient();
  const done = () => void qc.invalidateQueries({ queryKey: ["snippets"] });
  type B = { title: string; language: string; code: string; stdin: string };
  return {
    add: useMutation({ mutationFn: (b: B) => post<{ id: string }>("/snippets", b), onSuccess: done }),
    edit: useMutation({ mutationFn: (b: B & { id: string }) => post(`/snippets/${b.id}`, b, "PUT"), onSuccess: done }),
    remove: useMutation({ mutationFn: (id: string) => post(`/snippets/${id}`, undefined, "DELETE"), onSuccess: done }),
  };
}

export const useProblems = () => useQuery({ queryKey: ["problems"], queryFn: () => request<ProblemRow[]>("/problems") });
export const useProblemLists = () => useQuery({ queryKey: ["problem-lists"], queryFn: () => request<ProblemList[]>("/problem-lists"), staleTime: 300_000 });
export const useProblem = (slug: string) => useQuery({ queryKey: ["problem", slug], queryFn: () => request<Problem>(`/problems/${slug}`) });
export const useRunTests = (slug: string) => useMutation({ mutationFn: (b: { language: string; code: string }) => post<Judgement>(`/problems/${slug}/run`, b) });
export function useSubmit(slug: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (b: { language: string; code: string }) => post<Judgement>(`/problems/${slug}/submit`, b),
    onSuccess: () => {
      for (const k of ["submissions", "problems", "summary", "plan", "today", "paths"]) void qc.invalidateQueries({ queryKey: [k] });
    },
  });
}
export const useSubmissions = (problem?: string) =>
  useQuery({ queryKey: ["submissions", problem ?? "all"], queryFn: () => request<SubmissionRow[]>(`/submissions${problem ? `?problem=${problem}` : ""}`) });
export const useSubmission = (id: string | null) =>
  useQuery({ queryKey: ["submission", id], queryFn: () => request<Submission>(`/submissions/${id}`), enabled: !!id });
export function useReview(id: string) {
  const qc = useQueryClient();
  return useMutation({ mutationFn: () => post<CodeReview>(`/submissions/${id}/review`), onSuccess: () => void qc.invalidateQueries({ queryKey: ["submission", id] }) });
}

// ------------------------------------------------------------- interviews ---

export const useAISettings = () => useQuery({ queryKey: ["ai-settings"], queryFn: () => request<AISettings>("/ai/settings") });
export function useSaveAISettings() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: (b: { provider: string; model: string }) => post<AISettings>("/ai/settings", b, "PUT"), onSuccess: (d) => qc.setQueryData(["ai-settings"], d) });
}
export const useCheckAnswer = () => useMutation({ mutationFn: (b: { lesson_id: string; index: number; answer: string }) => post<AnswerCheck>("/qa/check", b) });

export const usePrompts = () => useQuery({ queryKey: ["prompts"], queryFn: () => request<InterviewPrompt[]>("/interviews/prompts") });
export const useSessions = () => useQuery({ queryKey: ["sessions"], queryFn: () => request<SessionRow[]>("/interviews") });
export const useTrends = () => useQuery({ queryKey: ["trends"], queryFn: () => request<{ created_at: string; dim: string; score: number }[]>("/interviews/trends") });
export const useSession = (id: string) => useQuery({ queryKey: ["session", id], queryFn: () => request<InterviewSession>(`/interviews/${id}`) });
export function useStartInterview() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: (prompt_id: string) => post<{ id: string }>("/interviews", { prompt_id }), onSuccess: () => void qc.invalidateQueries({ queryKey: ["sessions"] }) });
}
export function useGrade(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (answer: string) => post<{ grade: Grade; score: number }>(`/interviews/${id}/grade`, { answer }),
    onSuccess: () => { for (const k of ["session", "sessions", "prompts", "trends", "summary", "plan", "today"]) void qc.invalidateQueries({ queryKey: [k] }); },
  });
}
export const saveAnswer = (id: string, answer: string) => post(`/interviews/${id}/answer`, { answer }, "PUT");

/** Streams the interviewer's reply (server-sent events over a POST). */
export async function streamMessage(id: string, text: string, onDelta: (t: string) => void): Promise<string> {
  const res = await fetch(`/api/interviews/${id}/message`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }) });
  if (!res.ok || !res.body) {
    const b = await res.json().catch(() => ({}));
    throw new ApiError(res.status, (b.error as string) ?? `Request failed (${res.status})`);
  }
  const reader = res.body.getReader();
  const dec = new TextDecoder();
  let buf = "";
  let final = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    let i: number;
    while ((i = buf.search(/\r?\n\r?\n/)) >= 0) {
      const raw = buf.slice(0, i);
      buf = buf.slice(i).replace(/^\r?\n\r?\n/, "");
      let event = "message";
      let data = "";
      for (const line of raw.split(/\r?\n/)) {
        if (line.startsWith("event:")) event = line.slice(6).trim();
        else if (line.startsWith("data:")) data += line.slice(5).trim();
      }
      if (!data) continue;
      const d = JSON.parse(data);
      if (event === "delta") onDelta(d.text);
      else if (event === "done") final = d.text;
      else if (event === "error") throw new ApiError(500, d.error);
    }
  }
  return final;
}

// ------------------------------------------------------------------- plan ---

export const usePlanTemplates = () => useQuery({ queryKey: ["plan-templates"], queryFn: () => request<PlanTemplate[]>("/plan/templates"), staleTime: 300_000 });
export const usePlan = () => useQuery({ queryKey: ["plan"], queryFn: () => request<ActivePlan | null>("/plan") });
export const usePlanItems = (start: string, end: string) =>
  useQuery({ queryKey: ["plan", "items", start, end], queryFn: () => request<PlanItem[]>(`/plan/items?start=${start}&end=${end}`) });
export const useToday = () => useQuery({ queryKey: ["today"], queryFn: () => request<{ plan: { id: string; title: string } | null; today: PlanItem[]; overdue: PlanItem[]; ics_token: string | null }>("/today") });
export const usePlanPreview = () =>
  useMutation({ mutationFn: (b: { template_id: string | null; settings: PlanSettings }) => post<{ summary: PlanSummary; weeks: { week: string; minutes: number; lesson: number; lab: number; problem: number; review: number; mock: number }[]; end: string }>("/plan/preview", b) });
export function useCreatePlan() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: (b: { template_id: string | null; title?: string; settings: PlanSettings }) => post<{ id: string; summary: PlanSummary }>("/plan", b), onSuccess: () => { void qc.invalidateQueries({ queryKey: ["plan"] }); void qc.invalidateQueries({ queryKey: ["today"] }); } });
}
export function usePatchItem() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: (b: { id: string; status?: string; day?: string }) => post(`/plan/items/${b.id}`, { status: b.status, day: b.day }, "PATCH"), onSuccess: () => { void qc.invalidateQueries({ queryKey: ["plan"] }); void qc.invalidateQueries({ queryKey: ["today"] }); } });
}
export function useRebalance() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: () => post<PlanSummary>("/plan/rebalance"), onSuccess: () => { void qc.invalidateQueries({ queryKey: ["plan"] }); void qc.invalidateQueries({ queryKey: ["today"] }); } });
}
export function useEndPlan() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: () => post("/plan", undefined, "DELETE"), onSuccess: () => { void qc.invalidateQueries({ queryKey: ["plan"] }); void qc.invalidateQueries({ queryKey: ["today"] }); } });
}

// ------------------------------------------------------------------ auth ---

export type AuthUser = { id: string; username: string; email: string };
export type AuthStatus = { enabled: boolean; needs_setup: boolean; user: AuthUser | null };

export function useAuthStatus() {
  return useQuery({ queryKey: ["auth"], queryFn: () => request<AuthStatus>("/auth/status"), staleTime: 60_000, retry: false });
}

export type Profile = { level: string; target_date: string | null; days: string[]; minutes: number; tracks: string[]; strong: string[] };
export const useProfile = () => useQuery({ queryKey: ["profile"], queryFn: () => request<{ profile: Profile | null; needs_onboarding: boolean }>("/profile") });
export function useSaveProfile() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: (b: Profile) => post("/profile", b, "PUT"), onSuccess: () => void qc.invalidateQueries({ queryKey: ["profile"] }) });
}
export const useChangePassword = () => useMutation({ mutationFn: (b: { current: string; new: string }) => post("/auth/password", b) });
export function useReset() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: (b: { scopes: string[]; confirm: string }) => post<{ removed: Record<string, number> }>("/reset", b), onSuccess: () => void qc.invalidateQueries() });
}

export function useAuthAction<B>(path: "/auth/login" | "/auth/setup" | "/auth/logout") {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: B) => request<{ ok: boolean }>(path, { method: "POST", body: JSON.stringify(body ?? {}) }),
    onSuccess: () => {
      if (path === "/auth/logout") qc.removeQueries({ predicate: (q) => q.queryKey[0] !== "auth" });
      void qc.invalidateQueries();
    },
  });
}

// ------------------------------------------------------------------- labs ---

export type LabRow = { id: string; module_id: string; lesson_id: string | null; title: string; minutes: number; tasks: number; passed: number };
export type LabItem =
  | { type: "md"; text: string }
  | { type: "code"; code: string }
  | { type: "task"; title: string; text: string; starter: string; hints: string[]; passed: boolean; saved: string | null };
export type LabDetail = {
  id: string; title: string; minutes: number; lesson_id: string | null; module_id: string; items: LabItem[]; brief: string | null;
  live: { ready: boolean; provider: string; model: string; max_calls: number };
  tracing: string | null; language: "python" | "java";
};
export type LabResult = {
  stdout: string; stderr: string; exit_code: number | null; ms: number; timed_out: boolean; truncated: boolean; error: string | null;
  images: string[]; result: { passed: boolean; message: string } | null; traced: boolean;
  usage: { model: string; calls: number; input_tokens: number; output_tokens: number } | null;
};
export type LabRunBody = { item: number; code: Record<number, string>; live?: boolean };

export const useLabs = () => useQuery({ queryKey: ["labs"], queryFn: () => request<LabRow[]>("/labs") });
export const useLab = (id: string) => useQuery({ queryKey: ["lab", id], queryFn: () => request<LabDetail>(`/labs/${id}/detail`), enabled: !!id });
export const useLabRun = (id: string) => useMutation({ mutationFn: (b: LabRunBody) => post<LabResult>(`/labs/${id}/run`, b) });
export function useLabCheck(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (b: LabRunBody) => post<LabResult>(`/labs/${id}/check`, b),
    onSuccess: () => { void qc.invalidateQueries({ queryKey: ["labs"] }); void qc.invalidateQueries({ queryKey: ["lab", id] }); },
  });
}
export const labSolution = (id: string, item: number) => request<{ solution: string }>(`/labs/${id}/solution/${item}`);

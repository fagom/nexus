import { describe, expect, it } from "vitest";

import { clearDrafts, templateFor } from "./onboarding";
import { spread, studyDays } from "@/components/plan/StudyDays";

describe("study days", () => {
  it("picks exactly the number of days asked for, weekends first", () => {
    for (let n = 1; n <= 7; n++) expect(studyDays(spread(n, 90))).toHaveLength(n);
    expect(studyDays(spread(2, 120))).toEqual(["sat", "sun"]);
  });
  it("matches the plan template to the runway", () => {
    const ids = ["senior-staff-26w", "focused-12w", "sprint-8w", "crash-4w"];
    expect([4, 8, 12, 30].map((w) => templateFor(w, ids))).toEqual(["crash-4w", "sprint-8w", "focused-12w", "senior-staff-26w"]);
  });
  it("clears only code drafts", () => {
    const data: Record<string, string> = { "nexus.draft.two-sum.python": "x", "nexus.playground.go": "y", "nexus.lang": "go" };
    const store = Object.assign(Object.create({ removeItem(k: string) { delete data[k]; delete (this as Record<string, unknown>)[k]; } }), data) as Storage;
    clearDrafts(store);
    expect(Object.keys(store)).toEqual(["nexus.lang"]);
  });
});

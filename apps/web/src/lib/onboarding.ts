/** Pure helpers for onboarding and reset. */

/** The plan template closest to the time available: short runways get short plans. */
export function templateFor(weeks: number, ids: string[]): string | undefined {
  const want = weeks <= 5 ? "crash-4w" : weeks <= 10 ? "sprint-8w" : weeks <= 18 ? "focused-12w" : "senior-staff-26w";
  return ids.includes(want) ? want : ids[0];
}

/** Code the editor keeps in this browser: problem drafts and playground scratch code. */
export function clearDrafts(store: Storage = localStorage) {
  for (const k of Object.keys(store)) if (k.startsWith("nexus.draft.") || k.startsWith("nexus.playground.")) store.removeItem(k);
}

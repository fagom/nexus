import { useEffect, useState } from "react";

const KEY = "nexus.theme";
export type Theme = "light" | "dark";

function initial(): Theme {
  try {
    const t = localStorage.getItem(KEY);
    if (t === "light" || t === "dark") return t;
  } catch {
    /* private mode */
  }
  return matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
}

const listeners = new Set<(t: Theme) => void>();
let current: Theme = typeof window === "undefined" ? "dark" : initial();

export function applyTheme(t: Theme) {
  current = t;
  document.documentElement.classList.toggle("dark", t === "dark");
  try {
    localStorage.setItem(KEY, t);
  } catch {
    /* ignore */
  }
  listeners.forEach((l) => l(t));
}

export function useTheme(): [Theme, (t: Theme) => void] {
  const [t, set] = useState<Theme>(current);
  useEffect(() => {
    listeners.add(set);
    return () => void listeners.delete(set);
  }, []);
  return [t, applyTheme];
}

export function bootTheme() {
  applyTheme(initial());
}

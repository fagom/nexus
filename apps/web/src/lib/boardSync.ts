/** Saving the whiteboard: waits for a pause in drawing, keeps a local copy until the server has it,
 *  and never writes over a newer version from another tab or device. */
import { ApiError, request } from "@/api/client";

export type Scene = { elements: readonly unknown[]; appState: Record<string, unknown> };
export type SaveState = "saved" | "saving" | "error";
type Stored = { scene: Scene | null; version: number };

export type BoardIO = { get: () => Promise<Stored>; put: (scene: Scene, version: number) => Promise<{ version: number }> };

export const boardIO: BoardIO = {
  get: () => request<Stored>("/board"),
  put: (scene, version) => request<{ version: number }>("/board", { method: "PUT", body: JSON.stringify({ scene, version }) }),
};

type Options = {
  io?: BoardIO;
  /** Where the local copy is kept; one per account, so nobody inherits another's drawing. */
  key: string;
  onState: (state: SaveState, message?: string) => void;
  /** The server has a newer drawing than this panel: show it. */
  onReplace: (scene: Scene | null) => void;
  delay?: number;
  retry?: number;
};

export function createBoardSync({ io = boardIO, key, onState, onReplace, delay = 1000, retry = 10_000 }: Options) {
  let version = 0;
  let pending: Scene | null = null;
  let timer: ReturnType<typeof setTimeout> | undefined;
  let inflight: Promise<void> | null = null;

  const write = (name: string, value: Stored) => {
    try { localStorage.setItem(name, JSON.stringify(value)); } catch { /* full or private mode */ }
  };
  const read = (): Stored | null => {
    try { return JSON.parse(localStorage.getItem(key) ?? "null") as Stored | null; } catch { return null; }
  };
  /** Keep what could not be saved, out of the way of the next one. */
  const setAside = (value: Stored) => { write(`${key}.backup`, value); localStorage.removeItem(key); };

  const schedule = (ms: number) => {
    clearTimeout(timer);
    timer = setTimeout(() => void flush(), ms);
  };

  async function send(scene: Scene): Promise<void> {
    write(key, { scene, version });
    onState("saving");
    try {
      version = (await io.put(scene, version)).version;
      if (pending === scene) {
        pending = null;
        localStorage.removeItem(key);
        onState("saved");
      } else if (pending) {
        schedule(0);
      }
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) {
        setAside({ scene: pending ?? scene, version });
        pending = null;
        const newest = await io.get();
        version = newest.version;
        onReplace(newest.scene);
        onState("saved", "Changed somewhere else: showing the newest");
      } else {
        onState("error", e instanceof Error ? e.message : "Not saved");
        schedule(retry);
      }
    }
  }

  function flush(): Promise<void> {
    clearTimeout(timer);
    if (inflight) return inflight;
    if (!pending) return Promise.resolve();
    inflight = send(pending).finally(() => { inflight = null; });
    return inflight;
  }

  return {
    flush,
    /** The drawing to start from, including changes that never reached the server. */
    async load(): Promise<Scene | null> {
      const server = await io.get();
      version = server.version;
      const local = read();
      if (local?.scene && local.version === version) {
        pending = local.scene;
        schedule(delay);
        return local.scene;
      }
      if (local) setAside(local);
      return server.scene;
    },
    change(scene: Scene) {
      pending = scene;
      onState("saving");
      schedule(delay);
    },
    /** Put the unsaved drawing in local storage at once, for when the page is about to go. */
    stash() { if (pending) write(key, { scene: pending, version }); },
    /** Pick up drawings made elsewhere, unless this panel has unsaved ones of its own. */
    async refresh() {
      if (pending || inflight) return;
      const server = await io.get();
      if (!pending && !inflight && server.version !== version) {
        version = server.version;
        onReplace(server.scene);
      }
    },
  };
}

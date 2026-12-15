// @vitest-environment jsdom
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "@/api/client";

import { type BoardIO, createBoardSync, type Scene } from "./boardSync";

const scene = (id: string): Scene => ({ elements: [{ id }], appState: {} });

function server(start: { scene: Scene | null; version: number }) {
  const state = { ...start, down: false };
  const io: BoardIO = {
    get: async () => ({ scene: state.scene, version: state.version }),
    put: vi.fn(async (next: Scene, version: number) => {
      if (state.down) throw new Error("offline");
      if (version !== state.version) throw new ApiError(409, "changed elsewhere");
      state.scene = next;
      return { version: ++state.version };
    }),
  };
  return { state, io };
}

const make = (io: BoardIO) => {
  const seen = { states: [] as string[], replaced: [] as (Scene | null)[] };
  const sync = createBoardSync({ io, key: "b", onState: (s) => seen.states.push(s), onReplace: (s) => seen.replaced.push(s), delay: 5, retry: 60_000 });
  return { sync, seen };
};

beforeEach(() => localStorage.clear());

describe("board saving", () => {
  it("saves the latest drawing and drops the local copy", async () => {
    const { state, io } = server({ scene: null, version: 0 });
    const { sync, seen } = make(io);
    await sync.load();
    sync.change(scene("a"));
    sync.change(scene("b"));
    await sync.flush();
    expect(state.scene).toEqual(scene("b"));
    expect(io.put).toHaveBeenCalledTimes(1);
    expect(seen.states.at(-1)).toBe("saved");
    expect(localStorage.getItem("b")).toBeNull();
  });

  it("keeps a drawing that could not be saved and sends it next time", async () => {
    const { state, io } = server({ scene: null, version: 0 });
    const first = make(io);
    await first.sync.load();
    state.down = true;
    first.sync.change(scene("a"));
    await first.sync.flush();
    expect(first.seen.states.at(-1)).toBe("error");

    state.down = false;
    const second = make(io);
    expect(await second.sync.load()).toEqual(scene("a"));
    await second.sync.flush();
    expect(state.scene).toEqual(scene("a"));
  });

  it("does not overwrite a newer drawing from elsewhere", async () => {
    const { state, io } = server({ scene: scene("a"), version: 1 });
    const { sync, seen } = make(io);
    await sync.load();
    Object.assign(state, { scene: scene("theirs"), version: 2 });
    sync.change(scene("mine"));
    await sync.flush();
    expect(state.scene).toEqual(scene("theirs"));
    expect(seen.replaced).toEqual([scene("theirs")]);
    expect(localStorage.getItem("b.backup")).toContain("mine");
  });

  it("picks up drawings made elsewhere when nothing is unsaved", async () => {
    const { state, io } = server({ scene: scene("a"), version: 1 });
    const { sync, seen } = make(io);
    await sync.load();
    await sync.refresh();
    expect(seen.replaced).toEqual([]);
    Object.assign(state, { scene: scene("b"), version: 2 });
    await sync.refresh();
    expect(seen.replaced).toEqual([scene("b")]);
  });
});

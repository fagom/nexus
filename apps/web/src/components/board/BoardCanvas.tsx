/** The Excalidraw canvas itself. Heavy, so BoardPanel loads it only when the board is first opened. */
import "@excalidraw/excalidraw/index.css";
import "./board.css";

import { Excalidraw, getNonDeletedElements, hashElementsVersion } from "@excalidraw/excalidraw";
import type { ExcalidrawImperativeAPI, ExcalidrawInitialDataState } from "@excalidraw/excalidraw/types";
import { useEffect, useRef, useState } from "react";

import { createBoardSync, type SaveState, type Scene } from "@/lib/boardSync";
import { useTheme } from "@/lib/theme";

/** The save still running when the panel was last closed, so reopening does not read older data. */
let closing: Promise<void> = Promise.resolve();

export default function BoardCanvas({ owner, onState }: { owner: string; onState: (s: SaveState, message?: string) => void }) {
  const [theme] = useTheme();
  const [initial, setInitial] = useState<ExcalidrawInitialDataState | null>(null);
  const [failed, setFailed] = useState<string | null>(null);
  const api = useRef<ExcalidrawImperativeAPI | null>(null);
  const seen = useRef<string | null>(null);  // what the server or the last change already has
  const report = useRef(onState);
  report.current = onState;
  const sync = useRef<ReturnType<typeof createBoardSync> | null>(null);

  useEffect(() => {
    let live = true;
    const s = createBoardSync({
      key: `nexus.board.draft.${owner}`,
      onState: (state, message) => live && report.current(state, message),
      onReplace: (scene) => {
        if (!live || !api.current) return;
        seen.current = null;
        api.current.updateScene({ elements: (scene?.elements ?? []) as never, appState: (scene?.appState ?? {}) as never });
      },
    });
    sync.current = s;
    closing.then(() => s.load()).then(
      (scene) => live && setInitial({ elements: (scene?.elements ?? []) as never, appState: scene?.appState as never, scrollToContent: true }),
      (e: Error) => live && setFailed(e.message),
    );
    const onHide = () => {
      if (document.visibilityState === "hidden") { s.stash(); void s.flush(); } else { void s.refresh().catch(() => {}); }
    };
    const onLeave = () => s.stash();
    document.addEventListener("visibilitychange", onHide);
    window.addEventListener("pagehide", onLeave);
    return () => {
      live = false;
      document.removeEventListener("visibilitychange", onHide);
      window.removeEventListener("pagehide", onLeave);
      s.stash();
      closing = s.flush();
    };
  }, [owner]);

  if (failed) return <p className="p-4 text-sm text-destructive">The board could not be loaded: {failed}</p>;
  if (!initial) return <p className="p-4 text-sm text-muted-foreground">Loading the board…</p>;
  return (
    <Excalidraw
      theme={theme}
      initialData={initial}
      excalidrawAPI={(a) => {
        api.current = a;
        // Loaded late, the hand-drawn font leaves the first text measured too narrow and clipped.
        void document.fonts.load("20px Excalifont");
      }}
      UIOptions={{ tools: { image: false }, canvasActions: { saveToActiveFile: false } }}
      validateEmbeddable={false}
      onChange={(elements, appState) => {
        if (appState.isLoading) return;
        const signature = `${hashElementsVersion(elements)} ${appState.viewBackgroundColor} ${appState.gridModeEnabled}`;
        const first = seen.current === null;
        if (signature === seen.current) return;
        seen.current = signature;
        if (first) return;
        const scene: Scene = {
          elements: getNonDeletedElements(elements).filter((e) => e.type !== "image"),
          appState: { viewBackgroundColor: appState.viewBackgroundColor, gridModeEnabled: appState.gridModeEnabled },
        };
        sync.current?.change(scene);
      }}
    />
  );
}

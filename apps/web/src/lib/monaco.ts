// Bundle Monaco locally (no CDN), so the editor works offline and on a private server.
import { loader } from "@monaco-editor/react";
import * as monaco from "monaco-editor";
import EditorWorker from "monaco-editor/esm/vs/editor/editor.worker?worker";

self.MonacoEnvironment = { getWorker: () => new EditorWorker() };
loader.config({ monaco });

export function defineThemes() {
  monaco.editor.defineTheme("nexus-dark", {
    base: "vs-dark", inherit: true, rules: [],
    colors: { "editor.background": "#00000000", "editor.lineHighlightBackground": "#ffffff08", "editorGutter.background": "#00000000" },
  });
  monaco.editor.defineTheme("nexus-light", {
    base: "vs", inherit: true, rules: [],
    colors: { "editor.background": "#00000000", "editor.lineHighlightBackground": "#00000006", "editorGutter.background": "#00000000" },
  });
}
defineThemes();

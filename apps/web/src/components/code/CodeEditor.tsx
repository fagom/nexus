import Editor, { type OnMount } from "@monaco-editor/react";
import { useRef } from "react";

import "@/lib/monaco";
import { useTheme } from "@/lib/theme";

export function CodeEditor({ value, onChange, language, onRun, height = "100%", readOnly = false }: {
  value: string; onChange?: (v: string) => void; language: string; onRun?: () => void; height?: string | number; readOnly?: boolean;
}) {
  const [theme] = useTheme();
  const runRef = useRef(onRun);
  runRef.current = onRun;
  const mount: OnMount = (editor, monaco) => {
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, () => runRef.current?.());
  };
  return (
    <Editor
      height={height}
      language={language === "go" ? "go" : language}
      value={value}
      onChange={(v) => onChange?.(v ?? "")}
      onMount={mount}
      theme={theme === "dark" ? "nexus-dark" : "nexus-light"}
      options={{
        readOnly, minimap: { enabled: false }, fontSize: 13, fontFamily: "Paper Mono, ui-monospace, Menlo, monospace",
        scrollBeyondLastLine: false, tabSize: language === "go" ? 4 : 4, insertSpaces: language !== "go",
        automaticLayout: true, padding: { top: 10, bottom: 10 }, renderLineHighlight: "line", scrollbar: { verticalScrollbarSize: 8 },
      }}
    />
  );
}

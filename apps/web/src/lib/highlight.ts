/** A small syntax highlighter for the languages lessons show: comments, strings, numbers, keywords. */
export type Token = { text: string; kind: "plain" | "comment" | "string" | "number" | "keyword" | "key" };

const HASH = "#[^\\n]*", SLASH = "//[^\\n]*|/\\*[\\s\\S]*?\\*/";
const STRING = `"""[\\s\\S]*?"""|"(?:\\\\.|[^"\\\\\\n])*"|'(?:\\\\.|[^'\\\\\\n])*'|\`(?:\\\\.|[^\`\\\\])*\``;
const NUMBER = "\\b\\d[\\d_]*(?:\\.\\d+)?\\b";
const PY = "and as assert async await break class continue def elif else except False finally for from if import in is lambda None not or pass raise return True try while with yield";
const JS = "async await break case catch class const continue default else export extends false finally for from function if import in interface let new null of return switch throw true try type typeof undefined var while";

type Rules = { comment?: string; keywords?: string; key?: string };
const RULES: Record<string, Rules> = {
  python: { comment: HASH, keywords: PY },
  js: { comment: SLASH, keywords: JS },
  json: { key: '"(?:\\\\.|[^"\\\\\\n])*"(?=\\s*:)', keywords: "true false null", comment: SLASH },
  yaml: { comment: "(?<=^|\\s)#[^\\n]*", key: "(?<=^[ \\t-]*)[\\w./-]+(?=:(?:\\s|$))", keywords: "true false null" },
  bash: { comment: "(?<=^|\\s)#[^\\n]*", keywords: "if then else fi for do done while case esac export function" },
  html: { comment: "<!--[\\s\\S]*?-->", key: "</?[\\w-]+|/?>" },
};
const ALIAS: Record<string, string> = { py: "python", ts: "js", tsx: "js", typescript: "js", javascript: "js", jsonc: "json", yml: "yaml", sh: "bash", shell: "bash", console: "bash", xml: "html" };

export function highlight(code: string, lang: string): Token[] {
  const rules = RULES[ALIAS[lang] ?? lang];
  if (!rules) return [{ text: code, kind: "plain" }];
  const words = rules.keywords ? `\\b(?:${rules.keywords.split(" ").join("|")})\\b` : null;
  const parts = [["comment", rules.comment], ["key", rules.key], ["string", STRING], ["number", NUMBER], ["keyword", words]].filter((p) => p[1]);
  const re = new RegExp(parts.map(([k, p]) => `(?<${k}>${p})`).join("|"), "gm");
  const out: Token[] = [];
  let at = 0;
  for (const m of code.matchAll(re)) {
    if (m.index > at) out.push({ text: code.slice(at, m.index), kind: "plain" });
    const kind = Object.entries(m.groups ?? {}).find(([, v]) => v !== undefined)?.[0] as Token["kind"];
    out.push({ text: m[0], kind });
    at = m.index + m[0].length;
  }
  if (at < code.length) out.push({ text: code.slice(at), kind: "plain" });
  return out;
}

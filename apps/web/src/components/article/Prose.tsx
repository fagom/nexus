import { Check, Copy } from "lucide-react";
import { isValidElement, useMemo, useState, type ReactNode } from "react";
import ReactMarkdown, { type Components } from "react-markdown";
import { Link } from "react-router-dom";
import remarkGfm from "remark-gfm";

import { highlight } from "@/lib/highlight";
import { cn } from "@/lib/utils";

const plain = (n: ReactNode): string =>
  typeof n === "string" || typeof n === "number" ? String(n)
    : Array.isArray(n) ? n.map(plain).join("")
      : isValidElement<{ children?: ReactNode }>(n) ? plain(n.props.children) : "";

/** The id a heading gets, and what the lesson's contents list links to. */
export const slug = (text: string) => text.toLowerCase().replace(/[`*_]/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");

const TOKEN = {
  plain: "", comment: "italic text-muted-foreground", string: "text-(--code-string)", number: "text-(--code-number)",
  keyword: "text-(--code-keyword)", key: "text-(--code-key)",
} as const;

export function CodeBlock({ code, lang }: { code: string; lang: string }) {
  const [copied, setCopied] = useState(false);
  const tokens = useMemo(() => highlight(code, lang), [code, lang]);
  const copy = () => void navigator.clipboard.writeText(code).then(() => { setCopied(true); setTimeout(() => setCopied(false), 1500); });
  return (
    <div className="not-prose my-5 overflow-hidden rounded-xl border border-border bg-muted/40">
      <div className="flex items-center justify-between border-b border-border/70 px-4 py-1.5">
        <span className="font-mono text-[11px] text-muted-foreground">{lang || "text"}</span>
        <button type="button" onClick={copy} className="flex items-center gap-1 rounded px-1.5 py-0.5 text-[11px] text-muted-foreground hover:text-foreground">
          {copied ? <Check className="size-3" /> : <Copy className="size-3" />} {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <pre className="overflow-x-auto px-4 py-3 font-mono text-[13px] leading-relaxed" tabIndex={0}>
        <code>{tokens.map((t, i) => t.kind === "plain" ? t.text : <span key={i} className={TOKEN[t.kind]}>{t.text}</span>)}</code>
      </pre>
    </div>
  );
}

const COMPONENTS: Components = {
  h2: ({ children }) => <h2 id={slug(plain(children))} className="scroll-mt-6">{children}</h2>,
  h3: ({ children }) => <h3 id={slug(plain(children))} className="scroll-mt-6">{children}</h3>,
  a: ({ href = "", children }) => href.startsWith("/")
    ? <Link to={href}>{children}</Link>
    : <a href={href} target="_blank" rel="noreferrer">{children}</a>,
  pre: ({ children }) => {
    const el = Array.isArray(children) ? children[0] : children;
    if (!isValidElement<{ className?: string; children?: ReactNode }>(el)) return <pre>{children}</pre>;
    return <CodeBlock code={plain(el.props.children).replace(/\n$/, "")} lang={/language-(\S+)/.exec(el.props.className ?? "")?.[1] ?? ""} />;
  },
  table: ({ children }) => <div className="table-scroll my-5 rounded-xl border border-border"><table className="my-0">{children}</table></div>,
};

/** Markdown at reading size. `small` is for text inside a block. */
export function Prose({ children, small, className }: { children: string; small?: boolean; className?: string }) {
  return (
    <div className={cn("article-prose lesson-prose prose max-w-none dark:prose-invert prose-code:font-normal prose-code:before:content-none prose-code:after:content-none",
      small ? "prose-sm text-[15px] leading-relaxed [&>:first-child]:mt-0 [&>:last-child]:mb-0" : "text-[17px] leading-[1.75]", className)}>
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={COMPONENTS}>{children}</ReactMarkdown>
    </div>
  );
}

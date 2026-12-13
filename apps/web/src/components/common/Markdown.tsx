import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import { cn } from "@/lib/utils";

/** Markdown for lesson text and AI output. Lesson bodies may use <span class="term">…</span> and <code>,
 *  which we turn into markdown-safe equivalents rather than enabling raw HTML. */
export function Markdown({ children, className }: { children: string; className?: string }) {
  const src = children
    .replace(/<span class="term">(.*?)<\/span>/g, "**$1**")
    .replace(/<code>(.*?)<\/code>/g, "`$1`")
    .replace(/<em>(.*?)<\/em>/g, "*$1*");
  return (
    <div className={cn("lesson-prose prose prose-sm max-w-none dark:prose-invert prose-p:my-2 prose-pre:bg-muted prose-pre:text-foreground prose-code:before:content-none prose-code:after:content-none", className)}>
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={{ a: (p) => <a {...p} target="_blank" rel="noreferrer" /> }}>{src}</ReactMarkdown>
    </div>
  );
}

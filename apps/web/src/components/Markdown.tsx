// Renders Markdown (READMEs, SPECs, digests) in the app's style, with GitHub-flavored tables.
// Styled per element, so no typography plugin is needed. `CollapsibleMarkdown` shows the first
// part of a long document, cut between blocks, never through a line.

import { useState } from "react"
import ReactMarkdown, { type Components } from "react-markdown"
import remarkGfm from "remark-gfm"

import { TextButton } from "@/components/ui"

const components: Components = {
  h1: ({ node: _, ...props }) => (
    <h1 className="mt-8 mb-2 font-display text-[24px]/8 font-extrabold tracking-[-0.02em] first:mt-0" {...props} />
  ),
  h2: ({ node: _, ...props }) => (
    <h2 className="mt-7 mb-2 font-display text-name font-extrabold first:mt-0" {...props} />
  ),
  h3: ({ node: _, ...props }) => <h3 className="mt-5 mb-1.5 font-display text-[17px] font-bold first:mt-0" {...props} />,
  h4: ({ node: _, ...props }) => <h4 className="mt-4 mb-1 font-semibold first:mt-0" {...props} />,
  p: ({ node: _, ...props }) => <p className="my-2.5 max-w-[60ch]" {...props} />,
  ul: ({ node: _, ...props }) => <ul className="my-2.5 max-w-[60ch] list-disc space-y-1 pl-5" {...props} />,
  ol: ({ node: _, ...props }) => <ol className="my-2.5 max-w-[60ch] list-decimal space-y-1 pl-5" {...props} />,
  // Relative links point at files in the repo, which the app doesn't serve: show them as text.
  a: ({ node: _, href, ...props }) =>
    href && /^https?:\/\//.test(href) ? (
      <a href={href} target="_blank" rel="noreferrer" className="text-link underline hover:no-underline" {...props} />
    ) : (
      <span className="font-semibold" {...props} />
    ),
  code: ({ node: _, ...props }) => (
    <code className="rounded-[3px] bg-surface px-1 py-px font-mono text-[0.85em] [overflow-wrap:anywhere]" {...props} />
  ),
  pre: ({ node: _, ...props }) => (
    <pre
      className="my-4 overflow-x-auto rounded-box bg-surface p-4 font-mono text-[13px]/5 [&>code]:bg-transparent [&>code]:p-0 [&>code]:text-[13px] [&>code]:[overflow-wrap:normal]"
      {...props}
    />
  ),
  blockquote: ({ node: _, ...props }) => (
    <blockquote className="my-4 max-w-[60ch] border-y border-rule py-2 text-quiet" {...props} />
  ),
  table: ({ node: _, ...props }) => (
    <div className="my-4 overflow-x-auto">
      <table
        className="w-full min-w-max border-collapse text-left text-sm [&_code]:whitespace-nowrap [&_code]:[overflow-wrap:normal]"
        {...props}
      />
    </div>
  ),
  th: ({ node: _, ...props }) => (
    <th
      className="border-b-2 border-ink py-2 pr-5 align-bottom font-mono text-label font-normal tracking-[0.08em] text-quiet uppercase"
      {...props}
    />
  ),
  td: ({ node: _, ...props }) => <td className="border-b border-rule py-2 pr-5 align-top" {...props} />,
  hr: ({ node: _, ...props }) => <hr className="my-6 border-rule" {...props} />,
}

export function Markdown({ children }: { children: string }) {
  return (
    <div className="min-w-0 text-detail text-ink">
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
        {children}
      </ReactMarkdown>
    </div>
  )
}

/** The first part of a long Markdown document, cut at a heading or blank line outside code. */
function preview(markdown: string, limit: number): { text: string; cut: boolean } {
  const lines = markdown.split("\n")
  let inFence = false
  let chars = 0
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i]
    if (/^\s*(```|~~~)/.test(line)) inFence = !inFence
    if (!inFence && chars >= limit && (line.trim() === "" || /^#{1,6}\s/.test(line))) {
      const rest = lines.slice(i).join("\n").trim()
      if (rest) return { text: lines.slice(0, i).join("\n"), cut: true }
    }
    chars += line.length + 1
  }
  return { text: markdown, cut: false }
}

export function CollapsibleMarkdown({
  children,
  limit = 1400,
  more,
}: {
  children: string
  limit?: number
  more: string // e.g. "Show the whole README"
}) {
  const [expanded, setExpanded] = useState(false)
  const { text, cut } = preview(children, limit)
  return (
    <>
      <Markdown>{expanded || !cut ? children : text}</Markdown>
      {cut && (
        <TextButton className="mt-3" aria-expanded={expanded} onClick={() => setExpanded((e) => !e)}>
          {expanded ? "Show less" : more}
        </TextButton>
      )}
    </>
  )
}

// Docs tab: what the component is for (Use cases), how to call it (Signature) and a worked
// example (Example), each read from a section of the component's README.

import { Fragment, type ReactNode } from "react"

import type { ComponentDetail } from "@/api/components"
import { Markdown } from "@/components/Markdown"
import { Quiet, Section } from "@/components/ui"

/** The README split at its `## ` headings (outside code fences): the intro, then each section's body. */
export function readmeSections(readme: string): { intro: string; sections: Record<string, string> } {
  const sections: Record<string, string> = {}
  let current: string | null = null
  let fenced = false
  const intro: string[] = []
  const body: Record<string, string[]> = {}
  for (const line of readme.split("\n")) {
    if (line.startsWith("```")) fenced = !fenced
    if (!fenced && line.startsWith("## ")) {
      current = line.slice(3).trim()
      body[current] = []
      continue
    }
    if (!fenced && line.startsWith("# ")) continue
    if (current) body[current].push(line)
    else intro.push(line)
  }
  for (const [k, v] of Object.entries(body)) sections[k] = v.join("\n").trim()
  return { intro: intro.join("\n").trim(), sections }
}

/** The README's opening paragraph, without its pointer to SPEC.md: the component's description. */
export function readmeDescription(readme: string): string {
  return readmeSections(readme)
    .intro.replace(/\s+/g, " ")
    .replace(/\s*Rules are in \[SPEC\.md\]\(SPEC\.md\)\.?/, "")
    .trim()
}

/** Only the fenced code blocks of a section. */
function codeBlocks(markdown: string): string {
  return (markdown.match(/^```[\s\S]*?^```/gm) ?? []).join("\n\n")
}

export function ComponentDocs({ component }: { component: ComponentDetail }) {
  const { sections } = readmeSections(component.readme)
  const useCases = sections["Use cases"]
  const signature = sections["Signature"] && codeBlocks(sections["Signature"])
  const example = sections["Example"]
  return (
    <>
      <Section id="use-cases" title="Use cases">
        <div className="pt-4">{useCases ? <Markdown>{useCases}</Markdown> : <Missing part="Use cases" />}</div>
      </Section>
      <Section id="signature" title="Signature">
        <div className="pt-4">{signature ? <Markdown>{signature}</Markdown> : <Missing part="Signature" />}</div>
      </Section>
      <Section id="example" title="Code example">
        <div className="pt-4">{example ? <Markdown>{example}</Markdown> : <Missing part="Example" />}</div>
      </Section>
    </>
  )
}

function Missing({ part }: { part: string }) {
  return <Quiet>The README has no “{part}” section.</Quiet>
}

/** Docstrings and summaries use `backticks` for names: show those in the mono face. */
export function inlineCode(text: string): ReactNode {
  return text.split(/`([^`]+)`/).map((part, i) =>
    i % 2 ? (
      <code key={i} className="rounded-[3px] bg-surface px-1 font-mono text-[0.85em]">
        {part}
      </code>
    ) : (
      <Fragment key={i}>{part}</Fragment>
    ),
  )
}

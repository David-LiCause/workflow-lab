// Info view: how to call the component (signatures), then its README and SPEC.

import { Fragment, type ReactNode } from "react"

import type { ComponentDetail, Signature } from "@/api/components"
import { CollapsibleMarkdown } from "@/components/Markdown"
import { Quiet, Section } from "@/components/ui"

export function ComponentInfo({ component }: { component: ComponentDetail }) {
  return (
    <>
      <Section
        id="signatures"
        title="Signatures"
        aside={<span className="text-quiet">Exported from the package, read from the code</span>}
      >
        {component.signatures.length === 0 ? (
          <Quiet>None found. The component couldn't be imported, usually because its extra isn't installed.</Quiet>
        ) : (
          <ul>
            {component.signatures.map((s) => (
              <SignatureRow key={s.name} signature={s} />
            ))}
          </ul>
        )}
      </Section>
      <Section id="readme" title="README">
        <div className="pt-5">
          {component.readme ? (
            <CollapsibleMarkdown more="Show the whole README" limit={2000}>
              {component.readme}
            </CollapsibleMarkdown>
          ) : (
            <Missing file="README.md" />
          )}
        </div>
      </Section>
      <Section id="spec" title="SPEC" aside={<span className="text-quiet">The numbered rules the component follows</span>}>
        <div className="pt-5">
          {component.spec ? (
            <CollapsibleMarkdown more="Show every rule" limit={1200}>
              {component.spec}
            </CollapsibleMarkdown>
          ) : (
            <Missing file="SPEC.md" />
          )}
        </div>
      </Section>
    </>
  )
}

/** One exported name: the name, its signature (the return arrow never splits), its first doc paragraph. */
function SignatureRow({ signature: s }: { signature: Signature }) {
  // Methods come as "async (request: …)" or "(url: str, …)"; keep a space before a keyword.
  const sig = /^[a-z]/i.test(s.signature) ? ` ${s.signature}` : s.signature
  const [params, returns] = splitReturn(sig)
  return (
    <li className="grid gap-1 border-b border-rule py-3.5 sm:grid-cols-[minmax(0,15rem)_minmax(0,1fr)] sm:gap-6">
      <p className="font-mono text-[14px] font-semibold [overflow-wrap:anywhere]">{s.name}</p>
      <div className="min-w-0">
        <p className="font-mono text-[13px]/5 text-quiet [overflow-wrap:anywhere]">
          {params}
          {returns && <span className="whitespace-nowrap"> → {returns}</span>}
        </p>
        {s.doc && <p className="mt-1.5 max-w-[60ch] text-detail">{inlineCode(firstParagraph(s.doc))}</p>}
      </div>
    </li>
  )
}

function splitReturn(sig: string): [string, string | null] {
  const at = sig.lastIndexOf(" -> ")
  return at === -1 ? [sig, null] : [sig.slice(0, at), sig.slice(at + 4)]
}

/** Docstrings use `backticks` for names: show those in the mono face. */
function inlineCode(text: string): ReactNode {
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

function Missing({ file }: { file: string }) {
  return <Quiet>This component has no {file}.</Quiet>
}

function firstParagraph(doc: string) {
  return doc.split(/\n\s*\n/)[0].replace(/\s+/g, " ")
}

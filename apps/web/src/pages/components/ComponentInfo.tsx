// Info view: how to call the component (signatures), then its README and SPEC.

import type { ComponentDetail } from "@/api/components"
import { Card } from "@/components/tremor/Card"

import { Markdown } from "./Markdown"

export function ComponentInfo({ component }: { component: ComponentDetail }) {
  return (
    <div className="space-y-6">
      <Card>
        <h3 className="text-sm font-semibold text-gray-900 dark:text-gray-50">Signatures</h3>
        <p className="mt-1 text-xs text-gray-500">Exported from the component's package, read from the code.</p>
        {component.signatures.length === 0 ? (
          <p className="mt-4 text-sm text-gray-500">
            None found. The component couldn't be imported, usually because its extra isn't installed.
          </p>
        ) : (
          <ul className="mt-4 divide-y divide-gray-200 dark:divide-gray-800">
            {component.signatures.map((s) => (
              <li key={s.name} className="py-3 first:pt-0 last:pb-0">
                <p className="font-mono text-sm break-words">
                  <span className="font-medium text-gray-900 dark:text-gray-50">{s.name}</span>
                  <span className="text-gray-500">{s.signature}</span>
                </p>
                {s.doc && (
                  <p className="mt-1 text-sm text-gray-600 dark:text-gray-400">{firstParagraph(s.doc)}</p>
                )}
              </li>
            ))}
          </ul>
        )}
      </Card>
      <Card>
        <SectionLabel>README.md</SectionLabel>
        {component.readme ? <Markdown>{component.readme}</Markdown> : <Missing file="README.md" />}
      </Card>
      <Card>
        <details>
          <summary className="cursor-pointer select-none">
            <SectionLabel inline>SPEC.md</SectionLabel>
            <span className="ml-2 text-xs text-gray-500">numbered rules the component follows</span>
          </summary>
          <div className="mt-4">
            {component.spec ? <Markdown>{component.spec}</Markdown> : <Missing file="SPEC.md" />}
          </div>
        </details>
      </Card>
    </div>
  )
}

function SectionLabel({ children, inline = false }: { children: string; inline?: boolean }) {
  const Tag = inline ? "span" : "p"
  return (
    <Tag className={`font-mono text-xs font-medium text-gray-500 uppercase ${inline ? "" : "mb-3 block"}`}>
      {children}
    </Tag>
  )
}

function Missing({ file }: { file: string }) {
  return <p className="text-sm text-gray-500">This component has no {file}.</p>
}

function firstParagraph(doc: string) {
  return doc.split(/\n\s*\n/)[0].replace(/\s+/g, " ")
}

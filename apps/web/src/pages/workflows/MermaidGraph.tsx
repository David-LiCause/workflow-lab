// Renders a workflow graph from its Mermaid source (graph.get_graph().draw_mermaid()).

import { useEffect, useId, useState } from "react"

// Drawn in the app's roles (DESIGN.md): white nodes with grey borders on a white card, and the
// graph's start and end in indigo. Mermaid needs literal values, not CSS variables.
const themeVariables = {
  background: "#ffffff",
  primaryColor: "#ffffff",
  primaryTextColor: "#111827",
  primaryBorderColor: "#d1d5db",
  lineColor: "#9ca3af",
  fontFamily: '"Inter", system-ui, sans-serif',
  fontSize: "14px",
}
const themeCSS = `
  .node rect, .node polygon { stroke-width: 1.5px; }
  [id*="__start__"] :is(rect, path), [id*="__end__"] :is(rect, path) { fill: #eef2ff !important; stroke: #6366f1 !important; }
  .nodeLabel { font-weight: 500; }
`

export function MermaidGraph({ source }: { source: string }) {
  const id = `mermaid-${useId().replace(/[^a-zA-Z0-9]/g, "")}`
  const [svg, setSvg] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        // Loaded on demand: mermaid is large and only this view needs it.
        const mermaid = (await import("mermaid")).default
        mermaid.initialize({
          startOnLoad: false,
          securityLevel: "strict",
          theme: "base",
          themeVariables,
          themeCSS,
        })
        // LangGraph adds its own node colours (classDef lines); drop them so the theme applies.
        const result = await mermaid.render(id, source.replace(/^\s*classDef .*$/gm, ""))
        if (!cancelled) {
          setSvg(result.svg)
          setError(null)
        }
      } catch (e) {
        if (!cancelled) setError(e instanceof Error ? e.message : String(e))
      }
    })()
    return () => {
      cancelled = true
    }
  }, [id, source])

  if (error) return <p role="alert" className="text-detail text-danger">Couldn't draw the graph: {error}</p>
  if (!svg) return <p className="text-detail text-quiet">Drawing the graph…</p>
  return (
    <div
      className="flex justify-center overflow-x-auto [&_svg]:h-auto [&_svg]:max-w-full"
      // Mermaid output, rendered with securityLevel "strict" from the API's own graph source.
      dangerouslySetInnerHTML={{ __html: svg }}
    />
  )
}

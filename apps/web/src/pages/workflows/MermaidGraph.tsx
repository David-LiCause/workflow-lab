// Renders a workflow graph from its Mermaid source (graph.get_graph().draw_mermaid()).

import { useEffect, useId, useState } from "react"

const darkQuery = "(prefers-color-scheme: dark)"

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
          theme: window.matchMedia(darkQuery).matches ? "dark" : "neutral",
        })
        const result = await mermaid.render(id, source)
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

  if (error) return <p className="text-sm text-red-600">Couldn't draw the graph: {error}</p>
  if (!svg) return <p className="text-sm text-gray-500">Drawing graph…</p>
  return (
    <div
      className="flex justify-center overflow-x-auto [&_svg]:h-auto [&_svg]:max-w-full"
      // Mermaid output, rendered with securityLevel "strict" from the API's own graph source.
      dangerouslySetInnerHTML={{ __html: svg }}
    />
  )
}

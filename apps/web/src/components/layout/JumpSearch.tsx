// The header's search box: type part of a workflow's or component's name, then pick it from the
// menu (arrow keys and Enter, or click) to go to its page.

import { RiSearchLine } from "@remixicon/react"
import { useId, useMemo, useState } from "react"
import { useNavigate } from "react-router"

import { useComponents } from "@/api/components"
import { useWorkflows } from "@/api/workflows"
import { cx } from "@/lib/utils"

interface Match {
  kind: "Workflow" | "Component"
  name: string
  detail: string
  to: string
}

export function JumpSearch() {
  const workflows = useWorkflows()
  const components = useComponents()
  const navigate = useNavigate()
  const listId = useId()
  const [query, setQuery] = useState("")
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(0)

  const matches = useMemo<Match[]>(() => {
    const q = query.trim().toLowerCase()
    if (!q) return []
    const all: Match[] = [
      ...(workflows.data ?? []).map((w) => ({
        kind: "Workflow" as const,
        name: w.name,
        detail: `workflows/${w.project}`,
        to: `/workflows/${w.id}`,
      })),
      ...(components.data ?? []).map((c) => ({
        kind: "Component" as const,
        name: c.name,
        detail: c.summary,
        to: `/components/${c.name}`,
      })),
    ]
    return all.filter((m) => `${m.name} ${m.detail}`.toLowerCase().includes(q)).slice(0, 8)
  }, [query, workflows.data, components.data])

  const go = (match: Match) => {
    navigate(match.to)
    setQuery("")
    setOpen(false)
  }

  const showMenu = open && query.trim() !== ""

  return (
    <div className="relative">
      <RiSearchLine className="pointer-events-none absolute top-1/2 left-4 size-4.5 -translate-y-1/2 text-ink" aria-hidden />
      <input
        type="search"
        role="combobox"
        aria-expanded={showMenu}
        aria-controls={listId}
        aria-activedescendant={showMenu && matches[active] ? `${listId}-${active}` : undefined}
        aria-label="Search workflows and components"
        placeholder="Search workflows and components"
        value={query}
        onChange={(e) => {
          setQuery(e.target.value)
          setActive(0)
          setOpen(true)
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => setTimeout(() => setOpen(false), 120)}
        onKeyDown={(e) => {
          if (e.key === "ArrowDown") {
            e.preventDefault()
            setActive((a) => Math.min(a + 1, matches.length - 1))
          } else if (e.key === "ArrowUp") {
            e.preventDefault()
            setActive((a) => Math.max(a - 1, 0))
          } else if (e.key === "Enter" && matches[active]) {
            go(matches[active])
          } else if (e.key === "Escape") {
            setOpen(false)
          }
        }}
        className="h-11 w-full rounded-box bg-surface pr-4 pl-10.5 text-base text-ink focus:outline-2 focus:outline-ink"
      />
      {showMenu && (
        <ul
          id={listId}
          role="listbox"
          className="absolute inset-x-0 top-full z-20 mt-1.5 overflow-hidden rounded-box border border-rule bg-ground py-1.5 shadow-[0_12px_32px_rgb(0_0_0/0.12)]"
        >
          {matches.length === 0 ? (
            <li className="px-4 py-2.5 text-detail text-quiet">Nothing is named “{query.trim()}”.</li>
          ) : (
            matches.map((m, i) => (
              <li
                key={m.to}
                id={`${listId}-${i}`}
                role="option"
                aria-selected={i === active}
                onMouseDown={(e) => {
                  e.preventDefault()
                  go(m)
                }}
                onMouseEnter={() => setActive(i)}
                className={cx("flex cursor-pointer items-baseline gap-3 px-4 py-2", i === active && "bg-accent")}
              >
                <span className="w-24 shrink-0 font-mono text-label tracking-[0.08em] uppercase">{m.kind}</span>
                <span className="min-w-0">
                  <span className={cx("font-semibold", m.kind === "Component" && "font-mono text-[15px]")}>{m.name}</span>
                  <span className="block truncate text-sm text-quiet">{m.detail}</span>
                </span>
              </li>
            ))
          )}
        </ul>
      )}
    </div>
  )
}

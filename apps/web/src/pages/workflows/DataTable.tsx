// A dense, read-only table: small caps column labels, ruled rows, tabular figures, long cells
// truncated with the full text on hover. Scrolls sideways when the columns don't fit, with a fade
// at the right edge while columns are hidden. With `lead`, the first column names the row: it
// stays in view and is set bold.

import { useEffect, useRef, useState } from "react"

import { cx } from "@/lib/utils"

export interface DataColumn {
  key: string
  label: string
  title?: string // header tooltip, e.g. the SQL type
}

export function DataTable({
  columns,
  rows,
  cell,
  maxCellWidth = "max-w-xs",
  lead = false,
  className,
}: {
  columns: DataColumn[]
  rows: Record<string, unknown>[]
  cell: (row: Record<string, unknown>, key: string) => string
  maxCellWidth?: string
  lead?: boolean
  className?: string
}) {
  const scroller = useRef<HTMLDivElement>(null)
  const [moreRight, setMoreRight] = useState(false)
  useEffect(() => {
    const el = scroller.current
    if (!el) return
    const update = () => setMoreRight(el.scrollLeft + el.clientWidth < el.scrollWidth - 2)
    update()
    el.addEventListener("scroll", update)
    window.addEventListener("resize", update)
    return () => {
      el.removeEventListener("scroll", update)
      window.removeEventListener("resize", update)
    }
  }, [columns, rows])

  return (
    <div className={cx("relative", className)}>
    <div ref={scroller} className="overflow-x-auto">
      <table className="w-full border-collapse text-left text-detail whitespace-nowrap tabular-nums">
        <thead>
          <tr>
            {columns.map((c, ci) => (
              <th
                key={c.key}
                scope="col"
                title={c.title}
                className={cx(
                  "border-b border-ink py-2.5 pr-6 align-bottom font-mono text-label font-normal tracking-[0.08em] text-quiet uppercase",
                  lead && ci === 0 && "sticky left-0 z-10 bg-ground",
                )}
              >
                {c.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i} className="group">
              {columns.map((c, ci) => {
                const text = cell(row, c.key)
                return (
                  <td
                    key={c.key}
                    title={text}
                    className={cx(
                      "truncate border-b border-rule py-2.5 pr-6 group-hover:bg-surface",
                      maxCellWidth,
                      // The lead column stays in view when the table scrolls sideways.
                      lead && ci === 0 && "sticky left-0 z-10 bg-ground font-semibold",
                    )}
                  >
                    {text}
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
      {moreRight && (
        <div
          aria-hidden
          className="pointer-events-none absolute inset-y-0 right-0 w-12 bg-linear-to-r from-ground/0 to-ground"
        />
      )}
    </div>
  )
}

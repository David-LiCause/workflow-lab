// Generic, read-only browser for every table in a workflow's database: pick a table from the
// strip, search all columns, page through rows. Paging and search run on the server. Render it
// with `key={workflowId}` so its state resets when another workflow is picked.

import { RiSearchLine } from "@remixicon/react"
import { useEffect, useState } from "react"

import { useTableRows, type TableInfo } from "@/api/workflows"
import { ErrorText, Quiet, Strip, TextButton } from "@/components/ui"
import { cx } from "@/lib/utils"

import { DataTable } from "./DataTable"
import { formatCell, formatNumber } from "./format"

const PAGE_SIZE = 25

/** The column that names a row: title, then name, then an *_id, then id. */
function leadColumn(names: string[]): string | undefined {
  return (
    names.find((n) => n === "title") ??
    names.find((n) => n === "name") ??
    names.find((n) => n.endsWith("_id")) ??
    names.find((n) => n === "id")
  )
}

export function TableBrowser({ workflowId, tables }: { workflowId: string; tables: TableInfo[] }) {
  const [table, setTable] = useState(tables[0]?.name)
  const [searchInput, setSearchInput] = useState("")
  const [search, setSearch] = useState("")
  const [page, setPage] = useState(1)

  // Search after typing pauses.
  useEffect(() => {
    const timer = setTimeout(() => {
      setSearch(searchInput.trim())
      setPage(1)
    }, 300)
    return () => clearTimeout(timer)
  }, [searchInput])

  const rows = useTableRows(workflowId, table, { page, page_size: PAGE_SIZE, search })

  if (tables.length === 0) {
    return <Quiet>No database yet: run the workflow to create its tables.</Quiet>
  }

  const data = rows.data
  const columns = data?.columns.map((c) => ({ key: c.name, label: c.name, title: c.type })) ?? []
  const lead = leadColumn(columns.map((c) => c.key))
  if (lead) columns.unshift(...columns.splice(columns.findIndex((c) => c.key === lead), 1))
  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1
  const first = data && data.total > 0 ? (data.page - 1) * data.page_size + 1 : 0
  const last = data ? Math.min(data.page * data.page_size, data.total) : 0

  return (
    <div>
      <Strip
        ruled={false}
        label="Table"
        cells={tables.map((t) => ({
          key: t.name,
          label: t.name,
          value: formatNumber(t.row_count),
          detail: `rows · ${t.columns.length} columns`,
          chosen: t.name === table,
          onClick: () => {
            setTable(t.name)
            setPage(1)
          },
        }))}
      />
      <div className="mt-5 flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
        <div className="relative w-full sm:w-80">
          <RiSearchLine className="pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2" aria-hidden />
          <input
            type="search"
            aria-label={`Search every column in ${table ?? "the table"}`}
            placeholder={`Search ${table ?? ""}`}
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            className="h-10 w-full rounded-box bg-surface pr-3 pl-9.5 text-detail text-ink focus:outline-2 focus:outline-ink"
          />
        </div>
        {data && (
          <p className="text-base tabular-nums">
            <span className="font-semibold">
              {formatNumber(first)}–{formatNumber(last)}
            </span>{" "}
            of {formatNumber(data.total)} rows
          </p>
        )}
      </div>
      {rows.error && <ErrorText>{rows.error.message}</ErrorText>}
      {rows.isPending && <Quiet>Loading rows…</Quiet>}
      {data && (
        <>
          <DataTable
            className={cx("mt-4", rows.isPlaceholderData && "opacity-60")}
            columns={columns}
            lead={lead !== undefined}
            rows={data.rows}
            cell={(row, key) => formatCell(row[key])}
          />
          {data.total === 0 && <Quiet>No rows match “{search}”.</Quiet>}
          {pages > 1 && (
            <div className="mt-4 flex justify-end gap-6">
              <TextButton disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
                Previous page
              </TextButton>
              <TextButton disabled={page >= pages} onClick={() => setPage((p) => p + 1)}>
                Next page
              </TextButton>
            </div>
          )}
        </>
      )}
    </div>
  )
}

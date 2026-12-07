// Generic, read-only browser for every table in a workflow's database: pick a table, search all
// columns, page through rows. Paging and search run on the server. Render it with
// `key={workflowId}` so its state resets when another workflow is picked.

import { useEffect, useState } from "react"

import { useTableRows, type TableInfo } from "@/api/workflows"
import { Button } from "@/components/tremor/Button"
import { Input } from "@/components/tremor/Input"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeaderCell,
  TableRoot,
  TableRow,
} from "@/components/tremor/Table"
import { cx, focusRing } from "@/lib/utils"

import { formatCell, formatNumber } from "./format"

const PAGE_SIZE = 25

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
    return <p className="text-sm text-gray-500">No database yet: run the workflow to create its tables.</p>
  }

  const data = rows.data
  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1
  const first = data && data.total > 0 ? (data.page - 1) * data.page_size + 1 : 0
  const last = data ? Math.min(data.page * data.page_size, data.total) : 0

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2">
        {tables.map((t) => (
          <button
            key={t.name}
            type="button"
            onClick={() => {
              setTable(t.name)
              setPage(1)
            }}
            className={cx(
              "rounded-md border px-2.5 py-1 text-sm transition",
              t.name === table
                ? "border-blue-500 text-blue-600 dark:text-blue-500"
                : "border-gray-200 text-gray-700 hover:bg-gray-50 dark:border-gray-800 dark:text-gray-300 dark:hover:bg-gray-900",
              focusRing,
            )}
          >
            {t.name} <span className="text-gray-400 tabular-nums dark:text-gray-600">{formatNumber(t.row_count)}</span>
          </button>
        ))}
      </div>
      <Input
        type="search"
        placeholder={`Search ${table ?? ""}…`}
        value={searchInput}
        onChange={(e) => setSearchInput(e.target.value)}
        className="max-w-sm"
      />
      {rows.error && <p className="text-sm text-red-600">{rows.error.message}</p>}
      {data && (
        <>
          <TableRoot className={cx("max-h-[36rem]", rows.isPlaceholderData && "opacity-60")}>
            <Table>
              <TableHead className="sticky top-0 bg-white dark:bg-[#090E1A]">
                <TableRow>
                  {data.columns.map((c) => (
                    <TableHeaderCell key={c.name} title={c.type}>
                      {c.name}
                    </TableHeaderCell>
                  ))}
                </TableRow>
              </TableHead>
              <TableBody>
                {data.rows.map((row, i) => (
                  <TableRow key={i}>
                    {data.columns.map((c) => {
                      const text = formatCell(row[c.name])
                      return (
                        <TableCell key={c.name} className="max-w-xs truncate" title={text}>
                          {text}
                        </TableCell>
                      )
                    })}
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableRoot>
          {data.total === 0 && <p className="text-sm text-gray-500">No rows match.</p>}
          <div className="flex items-center justify-between gap-4">
            <p className="text-sm text-gray-500 tabular-nums">
              {formatNumber(first)}–{formatNumber(last)} of {formatNumber(data.total)}
            </p>
            <div className="flex gap-2">
              <Button variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
                Previous
              </Button>
              <Button variant="secondary" disabled={page >= pages} onClick={() => setPage((p) => p + 1)}>
                Next
              </Button>
            </div>
          </div>
        </>
      )}
    </div>
  )
}

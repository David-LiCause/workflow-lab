// A workflow's dashboard: KPI cards on top, then charts, tables and Markdown, from the API's
// per-workflow config. A widget whose table or file doesn't exist yet shows its error.

import { useDashboard, type BarWidget, type KpiWidget, type MarkdownWidget, type TableWidget, type Widget } from "@/api/workflows"
import { BarChart } from "@/components/tremor/BarChart"
import { Card } from "@/components/tremor/Card"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeaderCell,
  TableRoot,
  TableRow,
} from "@/components/tremor/Table"

import { formatCell, formatNumber, humanize } from "./format"
import { Markdown } from "./Markdown"

export function Dashboard({ workflowId }: { workflowId: string }) {
  const dashboard = useDashboard(workflowId)

  if (dashboard.isPending) return <p className="text-sm text-gray-500">Loading dashboard…</p>
  if (dashboard.error) return <p className="text-sm text-red-600">{dashboard.error.message}</p>

  const widgets = dashboard.data.widgets
  if (widgets.length === 0) {
    return <p className="text-sm text-gray-500">No dashboard configured for this workflow; browse its tables below.</p>
  }
  const kpis = widgets.filter((w): w is KpiWidget => w.kind === "kpi")
  const panels = widgets.filter((w) => w.kind !== "kpi")

  return (
    <div className="space-y-4">
      {kpis.length > 0 && (
        <dl className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {kpis.map((kpi) => (
            <KpiCard key={kpi.title} widget={kpi} />
          ))}
        </dl>
      )}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        {panels.map((widget) => (
          <Panel key={widget.title} widget={widget} />
        ))}
      </div>
    </div>
  )
}

function KpiCard({ widget }: { widget: KpiWidget }) {
  return (
    <Card className="p-4">
      <dt className="text-sm text-gray-500 dark:text-gray-500">{widget.title}</dt>
      <dd className="mt-1 text-2xl font-semibold text-gray-900 tabular-nums dark:text-gray-50">
        {formatNumber(widget.value, true)}
      </dd>
      {widget.error ? (
        <p className="mt-1 text-xs text-amber-600 dark:text-amber-500">{widget.error}</p>
      ) : (
        widget.detail && <p className="mt-1 text-xs text-gray-500">{widget.detail}</p>
      )}
    </Card>
  )
}

function Panel({ widget }: { widget: Exclude<Widget, KpiWidget> }) {
  // Tables and documents read better full width.
  const wide = widget.kind === "table" || widget.kind === "markdown"
  return (
    <Card className={wide ? "xl:col-span-2" : undefined}>
      <h3 className="text-sm font-medium text-gray-900 dark:text-gray-50">{widget.title}</h3>
      <div className="mt-4">
        {widget.error ? (
          <p className="text-sm text-amber-600 dark:text-amber-500">{widget.error}</p>
        ) : widget.kind === "bar" ? (
          <BarPanel widget={widget} />
        ) : widget.kind === "table" ? (
          <TablePanel widget={widget} />
        ) : (
          <MarkdownPanel widget={widget} />
        )}
      </div>
    </Card>
  )
}

function BarPanel({ widget }: { widget: BarWidget }) {
  if (widget.data.length === 0) return <p className="text-sm text-gray-500">No rows yet.</p>
  const vertical = widget.layout === "vertical"
  return (
    <BarChart
      data={widget.data}
      index={widget.index}
      categories={widget.categories}
      layout={widget.layout}
      type={widget.stacked ? "stacked" : "default"}
      showLegend={widget.categories.length > 1}
      allowDecimals={false}
      yAxisWidth={vertical ? 160 : 40}
      valueFormatter={(v) => formatNumber(v, true)}
      // Horizontal bars need room for every category label.
      style={vertical ? { height: Math.max(160, widget.data.length * 28 + 40) } : undefined}
      className={vertical ? undefined : "h-64"}
    />
  )
}

function TablePanel({ widget }: { widget: TableWidget }) {
  if (widget.rows.length === 0) return <p className="text-sm text-gray-500">No rows yet.</p>
  return (
    <TableRoot>
      <Table>
        <TableHead>
          <TableRow>
            {widget.columns.map((c) => (
              <TableHeaderCell key={c}>{humanize(c)}</TableHeaderCell>
            ))}
          </TableRow>
        </TableHead>
        <TableBody>
          {widget.rows.map((row, i) => (
            <TableRow key={i}>
              {widget.columns.map((c) => (
                <TableCell key={c} className="max-w-md truncate" title={formatCell(row[c])}>
                  {formatCell(row[c])}
                </TableCell>
              ))}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </TableRoot>
  )
}

function MarkdownPanel({ widget }: { widget: MarkdownWidget }) {
  return (
    <>
      {widget.source && <p className="mb-3 text-xs text-gray-500">{widget.source}</p>}
      <div className="max-h-[32rem] overflow-y-auto pr-2">
        <Markdown>{widget.content}</Markdown>
      </div>
    </>
  )
}

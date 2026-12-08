// A workflow's dashboard: a strip of figures, then charts, tables and Markdown, from the API's
// per-workflow config. A widget whose table or file doesn't exist yet shows its error.

import { useDashboard, type BarWidget, type KpiWidget, type MarkdownWidget, type TableWidget, type Widget } from "@/api/workflows"
import { CollapsibleMarkdown } from "@/components/Markdown"
import { ErrorText, Quiet, Strip, WarnText } from "@/components/ui"
import { BarChart } from "@/components/tremor/BarChart"

import { DataTable } from "./DataTable"
import { formatCell, formatNumber, humanize } from "./format"

export function Dashboard({ workflowId }: { workflowId: string }) {
  const dashboard = useDashboard(workflowId)

  if (dashboard.isPending) return <Quiet>Loading the dashboard…</Quiet>
  if (dashboard.error) return <ErrorText>{dashboard.error.message}</ErrorText>

  const widgets = dashboard.data.widgets
  if (widgets.length === 0) {
    return <Quiet>No dashboard is set up for this workflow. Its tables are below.</Quiet>
  }
  const kpis = widgets.filter((w): w is KpiWidget => w.kind === "kpi")
  const panels = widgets.filter((w) => w.kind !== "kpi")

  return (
    <div>
      {kpis.length > 0 && (
        <Strip
          ruled={false}
          cells={kpis.map((k) => ({
            key: k.title,
            label: k.title,
            value: formatNumber(k.value, true),
            detail: k.error ? <span className="text-warn">{k.error}</span> : k.detail || undefined,
          }))}
        />
      )}
      {panels.map((widget) => (
        <Panel key={widget.title} widget={widget} />
      ))}
    </div>
  )
}

function Panel({ widget }: { widget: Exclude<Widget, KpiWidget> }) {
  return (
    <div className="mt-10">
      <div className="mb-3 flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
        <h3 className="text-name font-semibold">{widget.title}</h3>
        {widget.kind === "markdown" && widget.source && (
          <span className="font-mono text-[13px] text-quiet">{widget.source}</span>
        )}
      </div>
      {widget.error ? (
        <WarnText>{widget.error}</WarnText>
      ) : widget.kind === "bar" ? (
        <BarPanel widget={widget} />
      ) : widget.kind === "table" ? (
        <TablePanel widget={widget} />
      ) : (
        <MarkdownPanel widget={widget} />
      )}
    </div>
  )
}

function BarPanel({ widget }: { widget: BarWidget }) {
  if (widget.data.length === 0) return <Quiet>No rows yet.</Quiet>
  const vertical = widget.layout === "vertical"
  return (
    <BarChart
      data={widget.data}
      index={widget.index}
      categories={widget.categories}
      colors={["blue", "cyan", "gray"]}
      layout={widget.layout}
      type={widget.stacked ? "stacked" : "default"}
      showLegend={widget.categories.length > 1}
      allowDecimals={false}
      yAxisWidth={vertical ? 180 : 40}
      valueFormatter={(v) => formatNumber(v, true)}
      // Horizontal bars need room for every category label.
      style={vertical ? { height: Math.max(160, widget.data.length * 28 + 40) } : undefined}
      className={vertical ? undefined : "h-64"}
    />
  )
}

function TablePanel({ widget }: { widget: TableWidget }) {
  if (widget.rows.length === 0) return <Quiet>No rows yet.</Quiet>
  return (
    <DataTable
      columns={widget.columns.map((c) => ({ key: c, label: humanize(c) }))}
      rows={widget.rows}
      cell={(row, key) => formatCell(row[key])}
      maxCellWidth="max-w-md"
    />
  )
}

function MarkdownPanel({ widget }: { widget: MarkdownWidget }) {
  return (
    <div className="rounded-box border border-rule p-6 shadow-xs">
      <CollapsibleMarkdown more="Show the whole digest">{widget.content}</CollapsibleMarkdown>
    </div>
  )
}

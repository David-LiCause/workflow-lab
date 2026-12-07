// Workflows tab: pick a workflow, then see its dashboard, graph, tables and README.

import { useState, type ReactNode } from "react"
import { Link, useParams } from "react-router"

import { useWorkflow, useWorkflows } from "@/api/workflows"
import { Card } from "@/components/tremor/Card"
import { cx, focusRing } from "@/lib/utils"

import { Dashboard } from "./Dashboard"
import { Markdown } from "./Markdown"
import { MermaidGraph } from "./MermaidGraph"
import { TableBrowser } from "./TableBrowser"

export default function WorkflowsPage() {
  const { workflowId } = useParams()
  const workflows = useWorkflows()
  const selectedId = workflowId ?? workflows.data?.[0]?.id
  const workflow = useWorkflow(selectedId)

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-lg font-semibold">Workflows</h1>
        <p className="text-sm text-gray-500">Pick a workflow to see its results.</p>
      </header>
      <nav aria-label="Workflows" className="flex flex-wrap gap-2">
        {workflows.isPending && <p className="text-sm text-gray-500">Loading workflows…</p>}
        {workflows.error && <p className="text-sm text-red-600">{workflows.error.message}</p>}
        {workflows.data?.map((w) => (
          <Link
            key={w.id}
            to={`/workflows/${w.id}`}
            className={cx(
              "rounded-md border px-3 py-1.5 text-sm transition",
              w.id === selectedId
                ? "border-blue-500 bg-white text-blue-600 dark:bg-gray-950 dark:text-blue-500"
                : "border-gray-200 text-gray-700 hover:bg-white dark:border-gray-800 dark:text-gray-300 dark:hover:bg-gray-950",
              focusRing,
            )}
          >
            {w.name}
          </Link>
        ))}
      </nav>
      {workflow.error && <p className="text-sm text-red-600">{workflow.error.message}</p>}
      {selectedId && workflow.data && (
        <div className="space-y-8">
          <section className="space-y-1">
            <h2 className="text-base font-semibold text-gray-900 dark:text-gray-50">{workflow.data.name}</h2>
            <p className="max-w-3xl text-sm text-gray-600 dark:text-gray-400">{workflow.data.description}</p>
          </section>
          <Section title="Dashboard">
            <Dashboard workflowId={selectedId} />
          </Section>
          <Section title="Tables">
            <Card>
              <TableBrowser key={selectedId} workflowId={selectedId} tables={workflow.data.tables} />
            </Card>
          </Section>
          <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
            <Section title="Graph">
              <Card>
                {workflow.data.graph_mermaid ? (
                  <MermaidGraph source={workflow.data.graph_mermaid} />
                ) : (
                  <p className="text-sm text-gray-500">The graph couldn't be loaded.</p>
                )}
              </Card>
            </Section>
            <Section title="README">
              <ReadmeCard readme={workflow.data.readme} />
            </Section>
          </div>
        </div>
      )}
    </div>
  )
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="space-y-3">
      <h2 className="text-sm font-semibold tracking-wide text-gray-500 uppercase">{title}</h2>
      {children}
    </section>
  )
}

function ReadmeCard({ readme }: { readme: string }) {
  const [expanded, setExpanded] = useState(false)
  if (!readme) return <Card className="text-sm text-gray-500">No README.</Card>
  return (
    <Card>
      <div className={cx("overflow-hidden", !expanded && "max-h-96")}>
        <Markdown>{readme}</Markdown>
      </div>
      <button
        type="button"
        onClick={() => setExpanded((e) => !e)}
        className={cx("mt-3 text-sm font-medium text-blue-600 hover:underline dark:text-blue-500", focusRing)}
      >
        {expanded ? "Show less" : "Show all"}
      </button>
    </Card>
  )
}

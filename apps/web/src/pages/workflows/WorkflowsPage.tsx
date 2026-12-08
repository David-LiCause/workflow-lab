// Workflows tab: /workflows is a grid of cards, one per workflow; /workflows/<id> is that
// workflow's page (heading, dashboard, tables, graph and README).

import { useParams } from "react-router"

import { useWorkflow, useWorkflows, type WorkflowDetail } from "@/api/workflows"
import { CollapsibleMarkdown } from "@/components/Markdown"
import {
  Breadcrumbs,
  Callout,
  Card,
  CardGrid,
  ErrorText,
  FactLine,
  PageHead,
  Quiet,
  Section,
} from "@/components/ui"

import { Dashboard } from "./Dashboard"
import { formatNumber } from "./format"
import { MermaidGraph } from "./MermaidGraph"
import { TableBrowser } from "./TableBrowser"

export default function WorkflowsPage() {
  const { workflowId } = useParams()
  return workflowId ? <WorkflowPage workflowId={workflowId} /> : <WorkflowIndex />
}

function WorkflowIndex() {
  const workflows = useWorkflows()
  const count = workflows.data?.length
  return (
    <>
      <PageHead title="Workflows" count={count !== undefined && `${count} workflow${count === 1 ? "" : "s"}`} />
      <p className="mt-4 max-w-[65ch] text-sm/6 text-quiet">
        Each one is a LangGraph graph under <code className="font-mono text-[0.9em]">workflows/</code>. Open one for
        its dashboard, tables, graph and README.
      </p>
      {workflows.isPending && <Quiet>Loading workflows…</Quiet>}
      {workflows.error && <ErrorText>{workflows.error.message}</ErrorText>}
      {workflows.data && (
        <CardGrid label="Workflows">
          {workflows.data.map((w) => (
            <Card
              key={w.id}
              to={`/workflows/${w.id}`}
              name={w.name}
              description={w.description}
              foot={`workflows/${w.project}`}
            />
          ))}
        </CardGrid>
      )}
      <div className="mt-10 max-w-md">
        <Callout title="Runs aren't recorded yet">
          Run a workflow from the command line or LangGraph Studio (
          <code className="font-mono text-[13px]">make studio</code>). Its results show up here.
        </Callout>
      </div>
    </>
  )
}

function WorkflowPage({ workflowId }: { workflowId: string }) {
  const workflow = useWorkflow(workflowId)
  return (
    <>
      {workflow.error && <ErrorText>{workflow.error.message}</ErrorText>}
      {workflow.isPending && <Quiet>Loading the workflow…</Quiet>}
      {workflow.data && <WorkflowView workflowId={workflowId} workflow={workflow.data} />}
    </>
  )
}

function WorkflowView({ workflowId, workflow }: { workflowId: string; workflow: WorkflowDetail }) {
  const rows = workflow.tables.reduce((sum, t) => sum + t.row_count, 0)
  const tableCount = workflow.tables.length
  return (
    <>
      <Breadcrumbs trail={[{ label: "Workflows", to: "/workflows" }, { label: workflow.name }]} />
      <PageHead
        title={workflow.name}
        count={
          tableCount === 0 ? (
            "No database yet"
          ) : (
            <>
              <span className="font-semibold">
                {tableCount} table{tableCount === 1 ? "" : "s"}
              </span>{" "}
              · {formatNumber(rows)} rows
            </>
          )
        }
      />
      <FactLine facts={[`workflows/${workflow.project}`, `graph ${workflow.id}`]} />
      <p className="mt-4 max-w-[65ch] text-sm/6 text-quiet">{workflow.description}</p>

      <Section id="dashboard" title="Dashboard">
        <Dashboard workflowId={workflowId} />
      </Section>
      <Section id="tables" title="Tables" aside={<span className="text-quiet">Read-only, from the workflow's database</span>}>
        <TableBrowser key={workflowId} workflowId={workflowId} tables={workflow.tables} />
      </Section>
      <Section id="graph" title="Graph">
        <div className="mt-5 rounded-box border border-rule p-6 shadow-xs">
          {workflow.graph_mermaid ? (
            <MermaidGraph source={workflow.graph_mermaid} />
          ) : (
            <Quiet>The graph couldn't be loaded.</Quiet>
          )}
        </div>
      </Section>
      <Section id="readme" title="README">
        <div className="pt-5">
          {workflow.readme ? (
            <CollapsibleMarkdown more="Show the whole README">{workflow.readme}</CollapsibleMarkdown>
          ) : (
            <Quiet>This workflow has no README.</Quiet>
          )}
        </div>
      </Section>
    </>
  )
}

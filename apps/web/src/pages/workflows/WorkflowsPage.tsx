// Workflows tab: the workflows in the rail; the chosen one's heading, dashboard, tables, graph and
// README at the right.

import { useParams } from "react-router"

import { useWorkflow, useWorkflows, type WorkflowDetail } from "@/api/workflows"
import { CollapsibleMarkdown } from "@/components/Markdown"
import {
  Breadcrumbs,
  Callout,
  ErrorText,
  FactLine,
  PageHead,
  Quiet,
  RailLayout,
  RailList,
  Section,
} from "@/components/ui"

import { Dashboard } from "./Dashboard"
import { formatNumber } from "./format"
import { MermaidGraph } from "./MermaidGraph"
import { TableBrowser } from "./TableBrowser"

export default function WorkflowsPage() {
  const { workflowId } = useParams()
  const workflows = useWorkflows()
  const selectedId = workflowId ?? workflows.data?.[0]?.id
  const workflow = useWorkflow(selectedId)

  const railFoot = (
    <Callout title="Runs aren't recorded yet">
      Run a workflow from the command line or LangGraph Studio (<code className="font-mono text-[13px]">make studio</code>
      ). Its results show up here.
    </Callout>
  )

  const rail = (
    <>
      <RailList
        label="Workflows"
        items={workflows.data?.map((w) => ({
          key: w.id,
          to: `/workflows/${w.id}`,
          name: w.name,
          current: w.id === selectedId,
          title: w.description,
        }))}
      >
        {workflows.isPending && <Quiet>Loading workflows…</Quiet>}
        {workflows.error && <ErrorText>{workflows.error.message}</ErrorText>}
      </RailList>
    </>
  )

  return (
    <RailLayout rail={rail} railFoot={railFoot}>
      {workflow.error && <ErrorText>{workflow.error.message}</ErrorText>}
      {selectedId && workflow.isPending && <Quiet>Loading the workflow…</Quiet>}
      {selectedId && workflow.data && <WorkflowView workflowId={selectedId} workflow={workflow.data} />}
    </RailLayout>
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
      <p className="mt-4 max-w-[52ch] text-lg/7">{workflow.description}</p>

      <Section id="dashboard" title="Dashboard">
        <Dashboard workflowId={workflowId} />
      </Section>
      <Section id="tables" title="Tables" aside={<span className="text-quiet">Read-only, from the workflow's database</span>}>
        <TableBrowser key={workflowId} workflowId={workflowId} tables={workflow.tables} />
      </Section>
      <Section id="graph" title="Graph">
        <div className="mt-5 rounded-box bg-surface p-6">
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

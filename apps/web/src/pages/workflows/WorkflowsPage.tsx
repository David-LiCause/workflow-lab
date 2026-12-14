// Workflows tab: /workflows is a grid of cards, one per workflow; /workflows/<id> is that
// workflow's page, with Graph (the default), Docs and Evals tabs. The tab is in the URL
// (?tab=docs, ?tab=evals), so links to any of them can be shared.

import { useParams, useSearchParams } from "react-router";

import {
  useWorkflow,
  useWorkflows,
  type WorkflowDetail,
} from "@/api/workflows";
import { Markdown } from "@/components/Markdown";
import { NotBuilt } from "@/components/NotBuilt";
import {
  Breadcrumbs,
  Callout,
  Card,
  CardGrid,
  ErrorText,
  FactLine,
  PageHead,
  Quiet,
  Tabs,
} from "@/components/ui";

import { MermaidGraph } from "./MermaidGraph";

type Tab = "graph" | "docs" | "evals";

export default function WorkflowsPage() {
  const { workflowId } = useParams();
  const [searchParams] = useSearchParams();
  const param = searchParams.get("tab");
  const tab: Tab = param === "docs" || param === "evals" ? param : "graph";
  return workflowId ? (
    <WorkflowPage workflowId={workflowId} tab={tab} />
  ) : (
    <WorkflowIndex />
  );
}

function WorkflowIndex() {
  const workflows = useWorkflows();
  const count = workflows.data?.length;
  return (
    <>
      <PageHead
        title="Workflows"
        count={
          count !== undefined && `${count} workflow${count === 1 ? "" : "s"}`
        }
      />
      <p className="mt-4 max-w-[65ch] text-sm/6 text-quiet">
        Each one is a LangGraph graph under{" "}
        <code className="font-mono text-[0.9em]">workflows/</code>. Open one for
        its graph, docs and evals.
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
          <code className="font-mono text-[13px]">make studio</code>). Its
          results show up here.
        </Callout>
      </div>
    </>
  );
}

function WorkflowPage({ workflowId, tab }: { workflowId: string; tab: Tab }) {
  const workflow = useWorkflow(workflowId);
  return (
    <>
      {workflow.error && <ErrorText>{workflow.error.message}</ErrorText>}
      {workflow.isPending && <Quiet>Loading the workflow…</Quiet>}
      {workflow.data && (
        <WorkflowView
          workflowId={workflowId}
          workflow={workflow.data}
          tab={tab}
        />
      )}
    </>
  );
}

function WorkflowView({
  workflowId,
  workflow,
  tab,
}: {
  workflowId: string;
  workflow: WorkflowDetail;
  tab: Tab;
}) {
  const base = `/workflows/${workflowId}`;
  return (
    <>
      <Breadcrumbs
        trail={[
          { label: "Workflows", to: "/workflows" },
          { label: workflow.name },
        ]}
      />
      <PageHead title={workflow.name} />
      <FactLine
        facts={[`workflows/${workflow.project}`, `graph ${workflow.id}`]}
      />
      <p className="mt-4 max-w-[65ch] text-sm/6 text-quiet">
        {workflow.description}
      </p>

      <Tabs
        className="mt-8"
        label="Workflow"
        tabs={[
          { key: "graph", label: "Graph", to: base, current: tab === "graph" },
          {
            key: "docs",
            label: "Docs",
            to: `${base}?tab=docs`,
            current: tab === "docs",
          },
          {
            key: "evals",
            label: "Evals",
            to: `${base}?tab=evals`,
            current: tab === "evals",
          },
        ]}
      />

      {tab === "graph" && (
        <div className="mt-6 rounded-box border border-rule p-6 shadow-xs">
          {workflow.graph_mermaid ? (
            <MermaidGraph source={workflow.graph_mermaid} />
          ) : (
            <Quiet>The graph couldn't be loaded.</Quiet>
          )}
        </div>
      )}

      {tab === "docs" && (
        <div className="pt-6">
          {workflow.readme ? (
            <Markdown>{workflow.readme}</Markdown>
          ) : (
            <Quiet>This workflow has no README.</Quiet>
          )}
        </div>
      )}

      {tab === "evals" && (
        <div className="max-w-xl pt-6">
          <NotBuilt
            title="Workflow evals"
            missing="The API doesn't report eval results for workflows yet. Once it does, they'll show here."
          />
        </div>
      )}
    </>
  );
}

// Workflows tab (Stream A). STUB: picker + selected workflow's basics, from the stub API.

import { Link, useParams } from "react-router"

import { useWorkflow, useWorkflows } from "@/api/workflows"
import { Card } from "@/components/tremor/Card"
import { cx } from "@/lib/utils"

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
      <div className="flex flex-wrap gap-2">
        {workflows.error && <p className="text-sm text-red-600">{workflows.error.message}</p>}
        {workflows.data?.map((w) => (
          <Link
            key={w.id}
            to={`/workflows/${w.id}`}
            className={cx(
              "rounded-md border px-3 py-1.5 text-sm",
              w.id === selectedId
                ? "border-blue-500 text-blue-600 dark:text-blue-500"
                : "border-gray-200 text-gray-700 dark:border-gray-800 dark:text-gray-300",
            )}
          >
            {w.name}
          </Link>
        ))}
      </div>
      {workflow.error && <p className="text-sm text-red-600">{workflow.error.message}</p>}
      {workflow.data && (
        <Card>
          <h2 className="font-medium">{workflow.data.name}</h2>
          <p className="mt-1 text-sm text-gray-500">{workflow.data.description}</p>
          <p className="mt-4 text-sm text-gray-500">
            Tables: {workflow.data.tables.map((t) => `${t.name} (${t.row_count})`).join(", ")}
          </p>
        </Card>
      )}
    </div>
  )
}

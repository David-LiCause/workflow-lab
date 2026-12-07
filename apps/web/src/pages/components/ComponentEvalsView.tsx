// Evals view. Shows "Not built yet" until the API reports eval results.

import { useComponentEvals } from "@/api/components"
import { NotBuilt } from "@/components/NotBuilt"
import { Badge } from "@/components/tremor/Badge"
import { Card } from "@/components/tremor/Card"

export function ComponentEvalsView({ name }: { name: string }) {
  const evals = useComponentEvals(name)

  if (evals.isPending) return <p className="text-sm text-gray-500">Loading evals…</p>
  if (evals.error) return <p className="text-sm text-red-600">{evals.error.message}</p>
  if (evals.data.status === "not_built") return <NotBuilt title="Evals" missing={evals.data.message} />

  return (
    <Card>
      {evals.data.results.length === 0 ? (
        <p className="text-sm text-gray-500">No eval results yet.</p>
      ) : (
        <table className="w-full text-left text-sm">
          <thead className="text-xs text-gray-500">
            <tr>
              <th className="pb-2 font-medium">Eval</th>
              <th className="pb-2 font-medium">Score</th>
              <th className="pb-2 font-medium">Result</th>
              <th className="pb-2 font-medium">Run</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-200 dark:divide-gray-800">
            {evals.data.results.map((r) => (
              <tr key={`${r.name}-${r.run_at}`}>
                <td className="py-2 font-mono">{r.name}</td>
                <td className="py-2 tabular-nums">{r.score.toFixed(2)}</td>
                <td className="py-2">
                  <Badge variant={r.passed ? "success" : "error"}>{r.passed ? "Pass" : "Fail"}</Badge>
                </td>
                <td className="py-2 text-gray-500">{new Date(r.run_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </Card>
  )
}

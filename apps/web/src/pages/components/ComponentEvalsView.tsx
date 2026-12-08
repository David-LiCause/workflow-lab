// Evals view. Shows "not built yet" until the API reports eval results.

import { useComponentEvals } from "@/api/components"
import { NotBuilt } from "@/components/NotBuilt"
import { ErrorText, Quiet, Section, Tag } from "@/components/ui"
import { cx } from "@/lib/utils"

export function ComponentEvalsView({ name }: { name: string }) {
  const evals = useComponentEvals(name)

  return (
    <Section id="evals" title="Evals" ruled={evals.data?.status === "ok"}>
      {evals.isPending ? (
        <Quiet>Loading evals…</Quiet>
      ) : evals.error ? (
        <ErrorText>{evals.error.message}</ErrorText>
      ) : evals.data.status === "not_built" ? (
        <NotBuilt title="Evals" missing={evals.data.message} />
      ) : evals.data.results.length === 0 ? (
        <Quiet>No eval results yet.</Quiet>
      ) : (
        <table className="w-full border-collapse text-left text-detail tabular-nums">
          <thead>
            <tr>
              {["Eval", "Score", "Result", "Run"].map((h) => (
                <th
                  key={h}
                  scope="col"
                  className="border-b border-ink py-2.5 pr-6 font-mono text-label font-normal tracking-[0.08em] text-quiet uppercase"
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {evals.data.results.map((r) => (
              <tr key={`${r.name}-${r.run_at}`}>
                <td className="border-b border-rule py-2.5 pr-6 font-mono">{r.name}</td>
                <td className="border-b border-rule py-2.5 pr-6">{r.score.toFixed(2)}</td>
                <td className="border-b border-rule py-2.5 pr-6">
                  {r.passed ? <Tag>Pass</Tag> : <span className={cx("font-semibold text-danger")}>Fail</span>}
                </td>
                <td className="border-b border-rule py-2.5 pr-6 text-quiet">{new Date(r.run_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </Section>
  )
}

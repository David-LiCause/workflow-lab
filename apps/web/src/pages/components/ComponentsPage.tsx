// Components tab (Stream B). STUB: list + selected component's basics and evals state.

import { Link, useParams } from "react-router"

import { useComponent, useComponentEvals, useComponents } from "@/api/components"
import { NotBuilt } from "@/components/NotBuilt"
import { Badge } from "@/components/tremor/Badge"
import { Card } from "@/components/tremor/Card"
import { cx } from "@/lib/utils"

export default function ComponentsPage() {
  const { componentName } = useParams()
  const components = useComponents()
  const selected = componentName ?? components.data?.[0]?.name
  const component = useComponent(selected)
  const evals = useComponentEvals(selected)

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-lg font-semibold">Components</h1>
        <p className="text-sm text-gray-500">Building blocks that workflow nodes call.</p>
      </header>
      <div className="flex flex-wrap gap-2">
        {components.error && <p className="text-sm text-red-600">{components.error.message}</p>}
        {components.data?.map((c) => (
          <Link
            key={c.name}
            to={`/components/${c.name}`}
            className={cx(
              "rounded-md border px-3 py-1.5 font-mono text-sm",
              c.name === selected
                ? "border-blue-500 text-blue-600 dark:text-blue-500"
                : "border-gray-200 text-gray-700 dark:border-gray-800 dark:text-gray-300",
            )}
          >
            {c.name}
          </Link>
        ))}
      </div>
      {component.error && <p className="text-sm text-red-600">{component.error.message}</p>}
      {component.data && (
        <Card>
          <div className="flex items-center gap-2">
            <h2 className="font-mono font-medium">{component.data.name}</h2>
            {component.data.extra && <Badge variant="neutral">extra: {component.data.extra}</Badge>}
          </div>
          <p className="mt-1 text-sm text-gray-500">{component.data.summary}</p>
        </Card>
      )}
      {evals.data?.status === "not_built" && <NotBuilt title="Evals" missing={evals.data.message} />}
    </div>
  )
}

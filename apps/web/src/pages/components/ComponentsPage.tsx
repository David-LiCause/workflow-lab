// Components tab: component list on the left; the selected component's Info or Evals on the right.
// The view is in the URL (?view=evals), so links to either view can be shared.

import { Link, useParams, useSearchParams } from "react-router"

import { useComponent, useComponents, type ComponentSummary } from "@/api/components"
import { Badge } from "@/components/tremor/Badge"
import { cx, focusRing } from "@/lib/utils"

import { ComponentEvalsView } from "./ComponentEvalsView"
import { ComponentInfo } from "./ComponentInfo"

const VIEWS = [
  { id: "info", label: "Info" },
  { id: "evals", label: "Evals" },
] as const
type View = (typeof VIEWS)[number]["id"]

export default function ComponentsPage() {
  const { componentName } = useParams()
  const [searchParams] = useSearchParams()
  const view: View = searchParams.get("view") === "evals" ? "evals" : "info"
  const components = useComponents()
  const selected = componentName ?? components.data?.[0]?.name

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-lg font-semibold text-gray-900 dark:text-gray-50">Components</h1>
        <p className="text-sm text-gray-500">Building blocks that workflow nodes call.</p>
      </header>
      <div className="grid gap-6 lg:grid-cols-[17rem_minmax(0,1fr)]">
        <nav aria-label="Components" className="flex flex-col gap-2">
          {components.isPending && <p className="text-sm text-gray-500">Loading…</p>}
          {components.error && <p className="text-sm text-red-600">{components.error.message}</p>}
          {components.data?.map((c) => (
            <ComponentLink key={c.name} component={c} active={c.name === selected} view={view} />
          ))}
        </nav>
        {selected && <ComponentDetailPane name={selected} view={view} />}
      </div>
    </div>
  )
}

function ComponentLink({ component, active, view }: { component: ComponentSummary; active: boolean; view: View }) {
  return (
    <Link
      to={{ pathname: `/components/${component.name}`, search: view === "evals" ? "?view=evals" : "" }}
      aria-current={active ? "page" : undefined}
      className={cx(
        "rounded-lg border px-3 py-2.5 transition",
        active
          ? "border-blue-500 bg-blue-50/50 dark:border-blue-500 dark:bg-blue-500/10"
          : "border-gray-200 hover:bg-gray-50 dark:border-gray-800 hover:dark:bg-gray-900",
        focusRing,
      )}
    >
      <span className="flex items-center justify-between gap-2">
        <span
          className={cx(
            "font-mono text-sm font-medium",
            active ? "text-blue-600 dark:text-blue-500" : "text-gray-900 dark:text-gray-50",
          )}
        >
          {component.name}
        </span>
        {component.extra && <Badge variant="neutral">{component.extra}</Badge>}
      </span>
      <span className="mt-1 line-clamp-2 block text-xs text-gray-500">{component.summary}</span>
    </Link>
  )
}

function ComponentDetailPane({ name, view }: { name: string; view: View }) {
  const component = useComponent(name)

  return (
    <section className="min-w-0 space-y-4">
      <div>
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="font-mono text-base font-semibold text-gray-900 dark:text-gray-50">{name}</h2>
          {component.data?.extra && <Badge variant="neutral">extra: {component.data.extra}</Badge>}
        </div>
        {component.data && <p className="mt-1 text-sm text-gray-500">{component.data.summary}</p>}
      </div>
      <div role="tablist" aria-label="Component views" className="flex gap-6 border-b border-gray-200 dark:border-gray-800">
        {VIEWS.map((v) => (
          <Link
            key={v.id}
            role="tab"
            aria-selected={v.id === view}
            to={{ pathname: `/components/${name}`, search: v.id === "evals" ? "?view=evals" : "" }}
            className={cx(
              "-mb-px border-b-2 px-1 pb-2 text-sm font-medium transition",
              v.id === view
                ? "border-blue-500 text-blue-600 dark:border-blue-500 dark:text-blue-500"
                : "border-transparent text-gray-500 hover:border-gray-300 hover:text-gray-700 dark:hover:border-gray-700 dark:hover:text-gray-300",
              focusRing,
            )}
          >
            {v.label}
          </Link>
        ))}
      </div>
      {view === "evals" ? (
        <ComponentEvalsView name={name} />
      ) : component.isPending ? (
        <p className="text-sm text-gray-500">Loading…</p>
      ) : component.error ? (
        <p className="text-sm text-red-600">{component.error.message}</p>
      ) : (
        <ComponentInfo component={component.data} />
      )}
    </section>
  )
}

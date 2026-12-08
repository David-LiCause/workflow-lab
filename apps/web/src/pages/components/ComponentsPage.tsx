// Components tab: the components in the rail; the chosen one's heading, then its Info or Evals,
// chosen from the strip. The view is in the URL (?view=evals), so links to either can be shared.

import { useParams, useSearchParams } from "react-router"

import { useComponent, useComponentEvals, useComponents } from "@/api/components"
import {
  Breadcrumbs,
  Callout,
  ErrorText,
  FactLine,
  PageHead,
  Quiet,
  RailLayout,
  RailList,
  Strip,
  Tag,
} from "@/components/ui"

import { ComponentEvalsView } from "./ComponentEvalsView"
import { ComponentInfo } from "./ComponentInfo"

type View = "info" | "evals"

const viewSearch = (view: View) => (view === "evals" ? "?view=evals" : "")

export default function ComponentsPage() {
  const { componentName } = useParams()
  const [searchParams] = useSearchParams()
  const view: View = searchParams.get("view") === "evals" ? "evals" : "info"
  const components = useComponents()
  const selected = componentName ?? components.data?.[0]?.name

  const railFoot = (
    <Callout title="Adding a component">
      Use the <code className="font-mono text-[13px]">new-component</code> skill: it writes the spec, tests, code and
      README.
    </Callout>
  )

  const rail = (
    <>
      <RailList
        label="Components"
        items={components.data?.map((c) => ({
          key: c.name,
          to: { pathname: `/components/${c.name}`, search: viewSearch(view) },
          name: <span className="font-mono text-[14px]">{c.name}</span>,
          current: c.name === selected,
          title: c.summary,
        }))}
      >
        {components.isPending && <Quiet>Loading components…</Quiet>}
        {components.error && <ErrorText>{components.error.message}</ErrorText>}
      </RailList>
    </>
  )

  return <RailLayout rail={rail} railFoot={railFoot}>{selected && <ComponentView name={selected} view={view} />}</RailLayout>
}

function ComponentView({ name, view }: { name: string; view: View }) {
  const component = useComponent(name)
  const evals = useComponentEvals(name)
  const exports = component.data?.signatures.length

  const evalsDetail = evals.data
    ? evals.data.status === "not_built"
      ? "not built yet"
      : `${evals.data.results.filter((r) => r.passed).length} passing`
    : "…"

  return (
    <>
      <Breadcrumbs trail={[{ label: "Components", to: "/components" }, { label: name }]} />
      <PageHead
        title={name}
        count={
          exports !== undefined && (
            <>
              <span className="font-semibold">{exports}</span> public name{exports === 1 ? "" : "s"}
            </>
          )
        }
      />
      {component.error && <ErrorText>{component.error.message}</ErrorText>}
      {component.data && (
        <>
          <FactLine
            facts={[
              `workflow_lab.components.${name}`,
              component.data.extra ? (
                <span>
                  extra <Tag>{component.data.extra}</Tag>
                </span>
              ) : (
                "no extra"
              ),
            ]}
          />
          <p className="mt-4 max-w-[52ch] text-lg/7">{component.data.summary}</p>
        </>
      )}
      <div className="mt-10">
        <Strip
          label="View"
          cells={[
            {
              key: "info",
              label: "Info",
              value: exports ?? "…",
              detail: "signatures, README, SPEC",
              chosen: view === "info",
              to: { pathname: `/components/${name}`, search: viewSearch("info") },
            },
            {
              key: "evals",
              label: "Evals",
              value: evals.data?.status === "ok" ? evals.data.results.length : "–",
              detail: evalsDetail,
              chosen: view === "evals",
              to: { pathname: `/components/${name}`, search: viewSearch("evals") },
            },
          ]}
        />
      </div>
      {view === "evals" ? (
        <ComponentEvalsView name={name} />
      ) : component.isPending ? (
        <Quiet>Loading…</Quiet>
      ) : (
        component.data && <ComponentInfo component={component.data} />
      )}
    </>
  )
}

// Components tab: /components is a grid of cards, one per component; /components/<name> is that
// component's page, with Docs and Evals tabs. The tab is in the URL (?tab=evals), so links to
// either can be shared.

import { useParams, useSearchParams } from "react-router"

import { useComponent, useComponents } from "@/api/components"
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
  Tag,
} from "@/components/ui"

import { ComponentEvalsView } from "./ComponentEvalsView"
import { ComponentDocs, inlineCode, readmeDescription } from "./ComponentDocs"

type Tab = "docs" | "evals"

export default function ComponentsPage() {
  const { componentName } = useParams()
  const [searchParams] = useSearchParams()
  const tab: Tab = searchParams.get("tab") === "evals" ? "evals" : "docs"
  return componentName ? <ComponentView name={componentName} tab={tab} /> : <ComponentIndex />
}

function ComponentIndex() {
  const components = useComponents()
  const count = components.data?.length
  return (
    <>
      <PageHead title="Components" count={count !== undefined && `${count} component${count === 1 ? "" : "s"}`} />
      <p className="mt-4 max-w-[65ch] text-sm/6 text-quiet">
        Reusable pieces under <code className="font-mono text-[0.9em]">workflow_lab.components</code>. Open one for
        its signatures, README, SPEC and evals.
      </p>
      {components.isPending && <Quiet>Loading components…</Quiet>}
      {components.error && <ErrorText>{components.error.message}</ErrorText>}
      {components.data && (
        <CardGrid label="Components">
          {components.data.map((c) => (
            <Card
              key={c.name}
              to={`/components/${c.name}`}
              name={<span className="font-mono text-[18px] font-semibold tracking-normal">{c.name}</span>}
              description={inlineCode(c.summary)}
              foot={c.extra ? <>extra <Tag>{c.extra}</Tag></> : "no extra"}
            />
          ))}
        </CardGrid>
      )}
      <div className="mt-10 max-w-md">
        <Callout title="Adding a component">
          Use the <code className="font-mono text-[13px]">new-component</code> skill: it writes the spec, tests, code
          and README.
        </Callout>
      </div>
    </>
  )
}

function ComponentView({ name, tab }: { name: string; tab: Tab }) {
  const component = useComponent(name)
  const description = component.data && (readmeDescription(component.data.readme) || component.data.summary)

  return (
    <>
      <Breadcrumbs trail={[{ label: "Components", to: "/components" }, { label: name }]} />
      <PageHead title={name} />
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
          <p className="mt-4 max-w-[65ch] text-sm/6 text-quiet">{inlineCode(description ?? "")}</p>
        </>
      )}
      <Tabs
        className="mt-8"
        label="Component"
        tabs={[
          { key: "docs", label: "Docs", to: `/components/${name}`, current: tab === "docs" },
          { key: "evals", label: "Evals", to: `/components/${name}?tab=evals`, current: tab === "evals" },
        ]}
      />
      {tab === "evals" ? (
        <ComponentEvalsView name={name} />
      ) : component.isPending ? (
        <Quiet>Loading…</Quiet>
      ) : (
        component.data && <ComponentDocs component={component.data} />
      )}
    </>
  )
}

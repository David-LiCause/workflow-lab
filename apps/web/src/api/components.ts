// Components tab contracts: mirror apps/api/src/workflow_lab_api/contracts/components.py.

import { useQuery } from "@tanstack/react-query"

import { apiGet } from "@/lib/api"

export interface ComponentSummary {
  name: string // package folder, e.g. "web_scraper"
  summary: string
  extra: string | null
}

export interface Signature {
  name: string
  signature: string
  doc: string
}

export interface ComponentDetail extends ComponentSummary {
  readme: string // Markdown
  spec: string // Markdown
  signatures: Signature[]
}

export interface EvalResult {
  name: string
  score: number
  passed: boolean
  run_at: string // ISO datetime
}

export interface ComponentEvals {
  component: string
  status: "not_built" | "ok"
  message: string // what's missing, when not built
  results: EvalResult[]
}

export function useComponents() {
  return useQuery({
    queryKey: ["components"],
    queryFn: () => apiGet<ComponentSummary[]>("/components"),
  })
}

export function useComponent(name: string | undefined) {
  return useQuery({
    queryKey: ["components", name],
    queryFn: () => apiGet<ComponentDetail>(`/components/${name}`),
    enabled: !!name,
  })
}

export function useComponentEvals(name: string | undefined) {
  return useQuery({
    queryKey: ["components", name, "evals"],
    queryFn: () => apiGet<ComponentEvals>(`/components/${name}/evals`),
    enabled: !!name,
  })
}

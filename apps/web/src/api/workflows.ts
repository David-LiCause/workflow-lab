// Workflows tab contracts: mirror apps/api/src/workflow_lab_api/contracts/workflows.py.

import { keepPreviousData, useQuery } from "@tanstack/react-query"

import { apiGet } from "@/lib/api"

export interface WorkflowSummary {
  id: string // graph id in langgraph.json
  project: string // folder under workflows/
  name: string
  description: string
}

export interface ColumnInfo {
  name: string
  type: string
}

export interface TableInfo {
  name: string
  row_count: number
  columns: ColumnInfo[]
}

export interface WorkflowDetail extends WorkflowSummary {
  readme: string // Markdown
  graph_mermaid: string // "" if the graph can't be loaded
  tables: TableInfo[]
}

// Dashboard: each widget carries its data; `error` is set when its table or file doesn't exist yet.

interface WidgetBase {
  title: string
  error: string | null
}

export interface KpiWidget extends WidgetBase {
  kind: "kpi"
  value: number | null
  detail: string
}

export interface BarWidget extends WidgetBase {
  kind: "bar"
  index: string
  categories: string[]
  data: Record<string, string | number>[]
  layout: "horizontal" | "vertical"
  stacked: boolean
}

export interface TableWidget extends WidgetBase {
  kind: "table"
  columns: string[]
  rows: Record<string, unknown>[]
}

export interface MarkdownWidget extends WidgetBase {
  kind: "markdown"
  content: string
  source: string | null // storage path of the file shown
}

export type Widget = KpiWidget | BarWidget | TableWidget | MarkdownWidget

export interface Dashboard {
  workflow_id: string
  widgets: Widget[]
}

export interface TableRows {
  table: string
  columns: ColumnInfo[]
  rows: Record<string, unknown>[]
  total: number // rows matching `search`
  page: number // 1-based
  page_size: number
}

export interface TableRowsParams {
  page?: number
  page_size?: number
  search?: string
}

export function useWorkflows() {
  return useQuery({
    queryKey: ["workflows"],
    queryFn: () => apiGet<WorkflowSummary[]>("/workflows"),
  })
}

export function useWorkflow(workflowId: string | undefined) {
  return useQuery({
    queryKey: ["workflows", workflowId],
    queryFn: () => apiGet<WorkflowDetail>(`/workflows/${workflowId}`),
    enabled: !!workflowId,
  })
}

export function useTableRows(workflowId: string | undefined, table: string | undefined, params: TableRowsParams = {}) {
  return useQuery({
    queryKey: ["workflows", workflowId, "tables", table, params],
    queryFn: () => apiGet<TableRows>(`/workflows/${workflowId}/tables/${table}`, { ...params }),
    enabled: !!workflowId && !!table,
    placeholderData: keepPreviousData, // keep the current page visible while the next loads
  })
}

export function useDashboard(workflowId: string | undefined) {
  return useQuery({
    queryKey: ["workflows", workflowId, "dashboard"],
    queryFn: () => apiGet<Dashboard>(`/workflows/${workflowId}/dashboard`),
    enabled: !!workflowId,
  })
}

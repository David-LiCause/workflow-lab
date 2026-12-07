// Workflows tab contracts: mirror apps/api/src/workflow_lab_api/contracts/workflows.py.

import { useQuery } from "@tanstack/react-query"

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
  graph_mermaid: string
  tables: TableInfo[]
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
  })
}

// Routes. Each tab's page lives in src/pages/<tab>/ and is owned by that tab's stream.

import { Navigate, Route, Routes } from "react-router"

import { AppLayout } from "@/components/layout/AppLayout"
import ComponentsPage from "@/pages/components/ComponentsPage"
import WorkflowsPage from "@/pages/workflows/WorkflowsPage"

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<Navigate to="/workflows" replace />} />
        <Route path="workflows/:workflowId?" element={<WorkflowsPage />} />
        <Route path="components/:componentName?" element={<ComponentsPage />} />
        <Route path="*" element={<Navigate to="/workflows" replace />} />
      </Route>
    </Routes>
  )
}

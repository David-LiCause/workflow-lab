// Shown wherever a view needs backend work that doesn't exist yet. Says what's missing.

import { RiToolsLine } from "@remixicon/react"

import { Badge } from "@/components/tremor/Badge"
import { Card } from "@/components/tremor/Card"

export function NotBuilt({ title, missing }: { title: string; missing: string }) {
  return (
    <Card className="flex flex-col items-center gap-3 py-10 text-center">
      <RiToolsLine className="size-6 text-gray-400 dark:text-gray-600" aria-hidden />
      <Badge variant="neutral">Not built yet</Badge>
      <h3 className="text-sm font-medium text-gray-900 dark:text-gray-50">{title}</h3>
      <p className="max-w-md text-sm text-gray-500 dark:text-gray-500">{missing}</p>
    </Card>
  )
}

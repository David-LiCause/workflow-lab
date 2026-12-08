// Shown wherever a view needs backend work that doesn't exist yet. Says what's missing.

import { Notice } from "@/components/ui"

export function NotBuilt({ title, missing }: { title: string; missing: string }) {
  return <Notice title={`${title} aren't built yet`}>{missing}</Notice>
}

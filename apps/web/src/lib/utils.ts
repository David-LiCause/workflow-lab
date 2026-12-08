// Tremor utilities (https://tremor.so): copied components import these from "@/lib/utils".

import clsx, { type ClassValue } from "clsx"
import { extendTailwindMerge } from "tailwind-merge"

// The app's named type sizes (index.css) are font sizes, not colours: without this, a later
// `text-quiet` would drop `text-label`.
const twMerge = extendTailwindMerge({
  extend: {
    classGroups: {
      "font-size": [{ text: ["display", "section", "name", "logo", "detail", "label"] }],
    },
  },
})

export function cx(...args: ClassValue[]) {
  return twMerge(clsx(...args))
}

// Focus is a 2px link-blue outline everywhere (DESIGN.md).
export const focusInput = ["focus:outline-2 focus:outline-offset-2 focus:outline-link"]

export const focusRing = ["outline outline-offset-2 outline-0 focus-visible:outline-2", "outline-link"]

export const hasErrorInput = [
  "ring-2",
  "border-red-500 dark:border-red-700",
  "ring-red-200 dark:ring-red-700/30",
]

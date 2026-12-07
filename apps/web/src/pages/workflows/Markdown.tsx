// Renders Markdown (READMEs, digests) with GitHub-flavored tables and lists.

import ReactMarkdown from "react-markdown"
import remarkGfm from "remark-gfm"

import { cx } from "@/lib/utils"

export function Markdown({ children, className }: { children: string; className?: string }) {
  return (
    <div
      className={cx(
        "space-y-3 text-sm leading-6 text-gray-700 dark:text-gray-300",
        "[&_h1]:text-base [&_h1]:font-semibold [&_h1]:text-gray-900 dark:[&_h1]:text-gray-50",
        "[&_h2]:pt-2 [&_h2]:text-sm [&_h2]:font-semibold [&_h2]:text-gray-900 dark:[&_h2]:text-gray-50",
        "[&_h3]:text-sm [&_h3]:font-medium [&_h3]:text-gray-900 dark:[&_h3]:text-gray-50",
        "[&_ul]:list-disc [&_ul]:space-y-1 [&_ul]:pl-5 [&_ol]:list-decimal [&_ol]:pl-5",
        "[&_a]:text-blue-600 [&_a]:hover:underline dark:[&_a]:text-blue-500",
        "[&_code]:rounded [&_code]:bg-gray-100 [&_code]:px-1 [&_code]:py-0.5 [&_code]:text-xs dark:[&_code]:bg-gray-900",
        "[&_pre]:overflow-x-auto [&_pre]:rounded-md [&_pre]:bg-gray-100 [&_pre]:p-3 dark:[&_pre]:bg-gray-900",
        "[&_pre_code]:bg-transparent [&_pre_code]:p-0",
        "[&_table]:w-full [&_table]:text-left [&_th]:border-b [&_th]:py-1.5 [&_th]:pr-4 [&_th]:font-medium",
        "[&_td]:border-b [&_td]:py-1.5 [&_td]:pr-4 [&_td]:border-gray-100 [&_th]:border-gray-200",
        "dark:[&_td]:border-gray-900 dark:[&_th]:border-gray-800",
        className,
      )}
    >
      <ReactMarkdown remarkPlugins={[remarkGfm]}>{children}</ReactMarkdown>
    </div>
  )
}

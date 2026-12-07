// Renders a component's README or SPEC. Styled per element, so no typography plugin is needed.

import ReactMarkdown, { type Components } from "react-markdown"
import remarkGfm from "remark-gfm"

const components: Components = {
  h1: ({ node: _, ...props }) => (
    <h1 className="mb-3 text-base font-semibold text-gray-900 dark:text-gray-50" {...props} />
  ),
  h2: ({ node: _, ...props }) => (
    <h2 className="mt-6 mb-2 text-sm font-semibold text-gray-900 dark:text-gray-50" {...props} />
  ),
  h3: ({ node: _, ...props }) => (
    <h3 className="mt-4 mb-2 text-sm font-medium text-gray-900 dark:text-gray-50" {...props} />
  ),
  h4: ({ node: _, ...props }) => (
    <h4 className="mt-3 mb-1 text-sm font-medium text-gray-900 dark:text-gray-50" {...props} />
  ),
  p: ({ node: _, ...props }) => <p className="my-2" {...props} />,
  ul: ({ node: _, ...props }) => <ul className="my-2 list-disc space-y-1 pl-5" {...props} />,
  ol: ({ node: _, ...props }) => <ol className="my-2 list-decimal space-y-1 pl-5" {...props} />,
  // Relative links point at files in the repo, which the app doesn't serve: show them as text.
  a: ({ node: _, href, ...props }) =>
    href && /^https?:\/\//.test(href) ? (
      <a
        href={href}
        target="_blank"
        rel="noreferrer"
        className="text-blue-600 hover:underline dark:text-blue-500"
        {...props}
      />
    ) : (
      <span className="font-medium" {...props} />
    ),
  code: ({ node: _, ...props }) => (
    <code
      className="rounded bg-gray-100 px-1 py-0.5 font-mono text-[0.8em] text-gray-900 dark:bg-gray-800 dark:text-gray-100"
      {...props}
    />
  ),
  pre: ({ node: _, ...props }) => (
    <pre
      className="my-3 overflow-x-auto rounded-md border border-gray-200 bg-gray-50 p-3 font-mono text-xs leading-relaxed dark:border-gray-800 dark:bg-gray-900 [&>code]:bg-transparent [&>code]:p-0 [&>code]:text-xs"
      {...props}
    />
  ),
  blockquote: ({ node: _, ...props }) => (
    <blockquote className="my-3 border-l-2 border-gray-300 pl-3 text-gray-500 dark:border-gray-700" {...props} />
  ),
  table: ({ node: _, ...props }) => (
    <div className="my-3 overflow-x-auto">
      <table className="w-full border-collapse text-left text-xs" {...props} />
    </div>
  ),
  th: ({ node: _, ...props }) => (
    <th
      className="border-b border-gray-200 px-2 py-1.5 font-medium text-gray-900 dark:border-gray-800 dark:text-gray-50"
      {...props}
    />
  ),
  td: ({ node: _, ...props }) => (
    <td className="border-b border-gray-100 px-2 py-1.5 align-top dark:border-gray-900" {...props} />
  ),
  hr: ({ node: _, ...props }) => <hr className="my-4 border-gray-200 dark:border-gray-800" {...props} />,
}

export function Markdown({ children }: { children: string }) {
  return (
    <div className="text-sm leading-relaxed text-gray-700 dark:text-gray-300">
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
        {children}
      </ReactMarkdown>
    </div>
  )
}

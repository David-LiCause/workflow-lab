// The app's building blocks (see DESIGN.md): the rail, the page heading, sections under a black
// rule, the strip of cells, tags, call-outs and the small text states. Pages compose these and
// use the token roles in index.css, never raw colours.

import type { ComponentPropsWithoutRef, ReactNode } from "react"
import { Link, type To } from "react-router"

import { cx, focusRing } from "@/lib/utils"

/** Small caps label in the mono face. */
export function Label({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <span className={cx("text-label font-medium text-quiet", className)}>{children}</span>
  )
}

/** A grid of cards, one per record: the index of a tab. */
export function CardGrid({ label, children }: { label: string; children: ReactNode }) {
  return (
    <ul aria-label={label} className="mt-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
      {children}
    </ul>
  )
}

/** One record as a card: its name, a short description, and facts at the foot. The whole card links. */
export function Card({
  to,
  name,
  description,
  foot,
}: {
  to: To
  name: ReactNode
  description: ReactNode
  foot?: ReactNode
}) {
  return (
    <li className="flex">
      <Link
        to={to}
        className={cx(
          "group flex w-full flex-col gap-2 rounded-box border border-rule bg-ground p-6 text-ink no-underline shadow-xs transition hover:border-gray-300 hover:shadow-sm",
          focusRing,
        )}
      >
        <span className="text-name font-semibold [overflow-wrap:anywhere] group-hover:text-link">
          {name}
        </span>
        <span className="line-clamp-4 text-sm/6 text-quiet">{description}</span>
        {foot && (
          <span className="mt-auto flex flex-wrap items-center gap-x-3 gap-y-1 pt-3 font-mono text-[13px] text-quiet">
            {foot}
          </span>
        )}
      </Link>
    </li>
  )
}

/** A grey call-out: a note beside the main content. */
export function Callout({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="rounded-box border border-rule bg-surface p-4">
      <p className="text-sm font-semibold">{title}</p>
      <div className="mt-1 text-sm text-quiet">{children}</div>
    </div>
  )
}

/** Breadcrumbs: Workflows / <record>. */
export function Breadcrumbs({ trail }: { trail: { label: string; to?: To }[] }) {
  return (
    <nav aria-label="Breadcrumb" className="mb-4 text-sm">
      <ol className="flex flex-wrap items-center gap-x-2 gap-y-1">
        {trail.map((crumb, i) => (
          <li key={i} className="flex items-center gap-2">
            {i > 0 && <span className="text-quiet" aria-hidden>/</span>}
            {crumb.to ? (
              <Link to={crumb.to} className="text-quiet no-underline hover:text-ink">
                {crumb.label}
              </Link>
            ) : (
              <span aria-current="page" className="font-medium text-ink">{crumb.label}</span>
            )}
          </li>
        ))}
      </ol>
    </nav>
  )
}

/** The record's large heading, with its count at the right. */
export function PageHead({ title, count, mono = false }: { title: string; count?: ReactNode; mono?: boolean }) {
  return (
    <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between sm:gap-8">
      <h1
        id="page-title"
        className={cx(
          "text-xl font-semibold text-balance [overflow-wrap:anywhere] sm:text-display",
          mono && "font-mono",
        )}
      >
        {title}
      </h1>
      {count && <p className="shrink-0 text-sm text-quiet sm:pb-1">{count}</p>}
    </div>
  )
}

/** One line of facts under the heading, in the mono face. */
export function FactLine({ facts }: { facts: ReactNode[] }) {
  return (
    <p className="mt-3 flex flex-wrap gap-x-5 gap-y-1 font-mono text-[13px]/5 text-quiet">
      {facts.map((fact, i) => (
        <span key={i}>{fact}</span>
      ))}
    </p>
  )
}

/** A section: its heading (and an aside at the right), then its content, under a hairline unless `ruled` is off. */
export function Section({
  id,
  title,
  aside,
  ruled = true,
  children,
}: {
  id?: string
  title: string
  aside?: ReactNode
  ruled?: boolean
  children: ReactNode
}) {
  return (
    <section id={id} aria-labelledby={id && `${id}-title`} className="mt-12 scroll-mt-6">
      <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-1 pb-3">
        <h2 id={id && `${id}-title`} className="text-section font-semibold">
          {title}
        </h2>
        {aside && <div className="text-sm">{aside}</div>}
      </div>
      <div className={cx(ruled && "border-t border-rule")}>{children}</div>
    </section>
  )
}

/** One card of a strip: a label, a value, a detail line. */
export interface StripCell {
  key: string
  label: ReactNode
  value: ReactNode
  detail?: ReactNode
  chosen?: boolean
  onClick?: () => void
  to?: To
}

/** A row of small cards (KPIs, or choices). Cards with onClick or `to` are choices; the chosen one is outlined in indigo. */
export function Strip({ cells, label, ruled: _ruled }: { cells: StripCell[]; label?: string; ruled?: boolean }) {
  const interactive = cells.some((c) => c.onClick || c.to)
  return (
    <div
      role={interactive ? "group" : undefined}
      aria-label={label}
      className="grid grid-cols-2 gap-3 pt-4 sm:grid-cols-[repeat(auto-fit,minmax(11rem,1fr))] sm:gap-4"
    >
      {cells.map((cell) => {
        const body = (
          <>
            <span className="text-sm font-semibold text-ink">{cell.label}</span>
            <span className="mt-1 text-2xl font-semibold tabular-nums text-ink">{cell.value}</span>
            {cell.detail && <span className="text-xs text-quiet">{cell.detail}</span>}
          </>
        )
        const className = cx(
          "flex min-w-0 flex-col gap-0.5 rounded-box border bg-ground p-4 text-left shadow-xs [overflow-wrap:anywhere]",
          cell.chosen ? "border-link ring-1 ring-link" : "border-rule",
          !cell.chosen && (cell.onClick || cell.to) && "cursor-pointer transition hover:border-gray-300 hover:shadow-sm",
          focusRing,
        )
        if (cell.to)
          return (
            <Link key={cell.key} to={cell.to} aria-current={cell.chosen ? "page" : undefined} className={cx(className, "no-underline")}>
              {body}
            </Link>
          )
        if (cell.onClick)
          return (
            <button key={cell.key} type="button" aria-pressed={cell.chosen} onClick={cell.onClick} className={className}>
              {body}
            </button>
          )
        return (
          <div key={cell.key} className={className}>
            {body}
          </div>
        )
      })}
    </div>
  )
}

/** Underlined tabs: each is a link, the current one in indigo. */
export function Tabs({
  label,
  tabs,
  className,
}: {
  label: string
  tabs: { key: string; label: ReactNode; to: To; current: boolean }[]
  className?: string
}) {
  return (
    <nav aria-label={label} className={cx("border-b border-rule", className)}>
      <ul className="-mb-px flex gap-6">
        {tabs.map((t) => (
          <li key={t.key}>
            <Link
              to={t.to}
              aria-current={t.current ? "page" : undefined}
              className={cx(
                "inline-flex border-b-2 px-1 pb-2.5 text-sm font-medium no-underline transition-colors",
                t.current ? "border-link text-link" : "border-transparent text-quiet hover:border-gray-300 hover:text-ink",
                focusRing,
              )}
            >
              {t.label}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  )
}

/** A small indigo badge: a component's extra, a flag. */
export function Tag({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <span
      className={cx(
        "inline-flex items-center rounded px-1.5 py-0.5 text-xs font-semibold whitespace-nowrap bg-accent text-on-accent ring-1 ring-indigo-500/30",
        className,
      )}
    >
      {children}
    </span>
  )
}

/** An action that reads as a link. */
export function TextButton({ className, ...props }: ComponentPropsWithoutRef<"button">) {
  return (
    <button
      type="button"
      className={cx(
        "cursor-pointer text-sm font-medium text-link hover:underline disabled:cursor-default disabled:text-quiet disabled:no-underline",
        className,
      )}
      {...props}
    />
  )
}

/** A grey notice for an unbuilt or empty view. */
export function Notice({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="mt-5 rounded-box border border-rule bg-surface px-5 py-4">
      <p className="text-name font-semibold">{title}</p>
      <p className="mt-1 max-w-[60ch] text-detail text-quiet">{children}</p>
    </div>
  )
}

export function Quiet({ children }: { children: ReactNode }) {
  return <p className="py-3 text-detail text-quiet">{children}</p>
}

export function ErrorText({ children }: { children: ReactNode }) {
  return (
    <p role="alert" className="py-3 text-detail text-danger">
      {children}
    </p>
  )
}

export function WarnText({ children }: { children: ReactNode }) {
  return <p className="py-3 text-detail text-warn">{children}</p>
}

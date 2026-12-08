// The app's building blocks (see DESIGN.md): the rail, the page heading, sections under a black
// rule, the strip of cells, tags, call-outs and the small text states. Pages compose these and
// use the token roles in index.css, never raw colours.

import type { ComponentPropsWithoutRef, ReactNode } from "react"
import { Link, type To } from "react-router"

import { cx } from "@/lib/utils"

/** Small caps label in the mono face. */
export function Label({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <span className={cx("font-mono text-label tracking-[0.08em] text-quiet uppercase", className)}>{children}</span>
  )
}

/**
 * Rail + main: the rail sits left on wide screens. On narrow ones its list comes first and its
 * call-out (`railFoot`) moves below the content, so the record's heading stays near the top.
 */
export function RailLayout({ rail, railFoot, children }: { rail: ReactNode; railFoot?: ReactNode; children: ReactNode }) {
  return (
    <div className="flex flex-col gap-10 lg:flex-row lg:items-start lg:gap-rail-gap">
      <aside className="flex shrink-0 flex-col gap-9 lg:w-rail">
        {rail}
        {railFoot && <div className="max-lg:hidden">{railFoot}</div>}
      </aside>
      <div className="min-w-0 flex-1">{children}</div>
      {railFoot && <div className="lg:hidden">{railFoot}</div>}
    </div>
  )
}

/** A labelled list of records in the rail; the chosen one sits on the accent. */
export function RailList({
  label,
  items,
  children,
}: {
  label: string
  items?: { key: string; to: To; name: ReactNode; meta?: ReactNode; current: boolean; title?: string }[]
  children?: ReactNode
}) {
  return (
    <nav aria-label={label} className="flex flex-col gap-2.5">
      <Label>{label}</Label>
      {children}
      {items && (
        <ul>
          {items.map((item) => (
            <li key={item.key} className="border-b border-rule">
              <Link
                to={item.to}
                title={item.title}
                aria-current={item.current ? "page" : undefined}
                className={cx(
                  "-mx-2 my-1 flex items-baseline justify-between gap-3 rounded-[6px] px-2 py-2 text-[15px]/5 no-underline",
                  item.current ? "bg-accent font-semibold text-on-accent" : "text-ink hover:bg-surface",
                )}
              >
                <span className="min-w-0 [overflow-wrap:anywhere]">{item.name}</span>
                {item.meta && <span className="shrink-0 font-mono text-label text-quiet">{item.meta}</span>}
              </Link>
            </li>
          ))}
        </ul>
      )}
    </nav>
  )
}

/** A grey call-out at the foot of a rail. */
export function Callout({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="rounded-box bg-surface p-4">
      <p className="font-display text-base font-bold">{title}</p>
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
              <Link to={crumb.to} className="text-link underline">
                {crumb.label}
              </Link>
            ) : (
              <span aria-current="page">{crumb.label}</span>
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
          "text-[36px]/[40px] font-extrabold tracking-[-0.035em] text-balance [overflow-wrap:anywhere] sm:text-display",
          mono ? "font-mono tracking-[-0.05em]" : "font-display",
        )}
      >
        {title}
      </h1>
      {count && <p className="shrink-0 text-base sm:pb-1.5">{count}</p>}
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

/** A section: its heading (and an aside at the right), then a 2px black rule unless `ruled` is off. */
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
    <section id={id} aria-labelledby={id && `${id}-title`} className="mt-14 scroll-mt-6">
      <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-1 pb-4">
        <h2 id={id && `${id}-title`} className="font-display text-section font-extrabold">
          {title}
        </h2>
        {aside && <div className="text-base">{aside}</div>}
      </div>
      <div className={cx(ruled && "border-t-2 border-ink")}>{children}</div>
    </section>
  )
}

/** One cell of a strip: a small caps label, a value, a detail line. */
export interface StripCell {
  key: string
  label: ReactNode
  value: ReactNode
  detail?: ReactNode
  chosen?: boolean
  onClick?: () => void
  to?: To
}

/**
 * A row of cells under a 2px black rule (off with `ruled={false}` when a section's rule is
 * already above it). Cells with onClick or `to` are choices; the chosen one is on the accent.
 */
export function Strip({ cells, label, ruled = true }: { cells: StripCell[]; label?: string; ruled?: boolean }) {
  const interactive = cells.some((c) => c.onClick || c.to)
  return (
    <div
      role={interactive ? "group" : undefined}
      aria-label={label}
      className={cx(
        "grid grid-cols-2 border-b border-b-rule sm:flex sm:overflow-x-auto",
        ruled && "border-t-2 border-t-ink",
      )}
    >
      {cells.map((cell, i) => {
        const body = (
          <>
            <Label className={cx(cell.chosen && "text-on-accent")}>{cell.label}</Label>
            <span className="font-display text-[26px]/8 font-extrabold tabular-nums">{cell.value}</span>
            {cell.detail && <span className={cx("text-label", !cell.chosen && "text-quiet")}>{cell.detail}</span>}
          </>
        )
        const className = cx(
          "flex min-w-0 grow basis-0 flex-col gap-0.5 px-3.5 py-3 text-left [overflow-wrap:anywhere] sm:min-w-32",
          // Phones: two columns, so odd cells start a row; wider: one row of cells.
          i % 2 === 1 && "border-l border-rule",
          i > 1 && "border-t border-rule sm:border-t-0",
          i > 0 && "sm:border-l sm:border-rule",
          cell.chosen ? "bg-accent text-on-accent" : (cell.onClick || cell.to) && "cursor-pointer hover:bg-surface",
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

/** A small tag on the accent, in the mono face: a component's extra, a flag. */
export function Tag({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <span
      className={cx(
        "inline-flex items-center rounded-[2px] bg-accent px-1.5 py-px font-mono text-label font-medium whitespace-nowrap text-on-accent",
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
        "cursor-pointer font-medium text-link underline underline-offset-3 hover:no-underline disabled:cursor-default disabled:text-quiet disabled:no-underline",
        className,
      )}
      {...props}
    />
  )
}

/** A grey notice for an unbuilt or empty view. */
export function Notice({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="mt-5 rounded-box bg-surface px-5 py-4">
      <p className="font-display text-name font-extrabold">{title}</p>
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

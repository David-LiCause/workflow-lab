// App shell: the header (name, search, the tabs as icon links), the page, and the footer.

import { RiFlowChart, RiStackLine, type RemixiconComponentType } from "@remixicon/react"
import { Link, NavLink, Outlet } from "react-router"

import { cx } from "@/lib/utils"

import { JumpSearch } from "./JumpSearch"

const navigation: { name: string; to: string; icon: RemixiconComponentType }[] = [
  { name: "Workflows", to: "/workflows", icon: RiFlowChart },
  { name: "Components", to: "/components", icon: RiStackLine },
]

export function AppLayout() {
  return (
    <div className="flex min-h-screen flex-col">
      <header className="border-b border-rule">
        <div className="flex flex-wrap items-center gap-x-10 gap-y-3 px-4 py-4 sm:px-8 lg:px-gutter lg:py-5">
          <Link to="/" className="order-1 shrink-0 font-display text-logo font-extrabold text-ink no-underline lg:w-[calc(var(--spacing-rail)+var(--spacing-rail-gap)-2.5rem)]">
            workflow-lab
          </Link>
          <div className="order-3 w-full sm:order-2 sm:w-auto sm:flex-1">
            <JumpSearch />
          </div>
          <nav aria-label="Main" className="order-2 ml-auto flex shrink-0 items-center gap-6 sm:order-3 sm:gap-8">
            {navigation.map((item) => (
              <NavLink key={item.to} to={item.to} className="group flex flex-col items-center gap-0.5 text-ink no-underline">
                {({ isActive }) => (
                  <>
                    <span className={cx("rounded-[4px] p-0.5", isActive && "max-sm:bg-accent")}>
                      <item.icon className="size-5" aria-hidden />
                    </span>
                    <span
                      className={cx(
                        "rounded-[2px] px-1 text-sm font-medium max-sm:sr-only",
                        isActive ? "bg-accent text-on-accent" : "group-hover:text-link",
                      )}
                    >
                      {item.name}
                    </span>
                  </>
                )}
              </NavLink>
            ))}
          </nav>
        </div>
      </header>
      <main className="flex-1 px-4 pt-8 pb-16 sm:px-8 lg:px-gutter lg:pt-10">
        <Outlet />
      </main>
      <footer className="border-t border-rule">
        <div className="flex flex-col gap-4 px-4 py-10 sm:px-8 lg:flex-row lg:items-start lg:justify-between lg:px-gutter">
          <div>
            <p className="font-display text-xl font-extrabold tracking-[-0.03em]">workflow-lab</p>
            <p className="text-sm text-quiet">A workbench for agentic workflows and their components</p>
          </div>
          <nav aria-label="Footer" className="flex flex-wrap gap-x-6 gap-y-2 text-sm">
            {navigation.map((item) => (
              <Link key={item.to} to={item.to} className="text-ink underline-offset-3 hover:underline">
                {item.name}
              </Link>
            ))}
          </nav>
        </div>
      </footer>
    </div>
  )
}

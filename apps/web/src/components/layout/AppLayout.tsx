// App shell: a fixed sidebar with the name and the two tabs (a top bar on narrow screens), then the page.

import { RiFlowChart, RiStackLine, type RemixiconComponentType } from "@remixicon/react"
import { Link, NavLink, Outlet } from "react-router"

import { cx, focusRing } from "@/lib/utils"

const navigation: { name: string; to: string; icon: RemixiconComponentType }[] = [
  { name: "Workflows", to: "/workflows", icon: RiFlowChart },
  { name: "Components", to: "/components", icon: RiStackLine },
]

function NavItems({ className }: { className?: string }) {
  return (
    <ul role="list" className={className}>
      {navigation.map((item) => (
        <li key={item.to}>
          <NavLink
            to={item.to}
            className={({ isActive }) =>
              cx(
                "flex items-center gap-x-2 rounded-box px-2 py-1.5 text-sm font-medium whitespace-nowrap no-underline transition-colors lg:gap-x-2.5 lg:px-2.5 lg:py-2",
                isActive ? "text-link" : "text-gray-700 hover:bg-gray-100 hover:text-ink",
                focusRing,
              )
            }
          >
            <item.icon className="size-4 shrink-0" aria-hidden />
            {item.name}
          </NavLink>
        </li>
      ))}
    </ul>
  )
}

function Logo() {
  return (
    <Link to="/" className="text-logo font-semibold whitespace-nowrap text-ink no-underline">
      workflow-lab
    </Link>
  )
}

export function AppLayout() {
  return (
    <div className="min-h-screen">
      {/* Sidebar (lg and up) */}
      <aside className="hidden lg:fixed lg:inset-y-0 lg:z-40 lg:flex lg:w-60 lg:flex-col lg:gap-y-8 lg:border-r lg:border-rule lg:bg-ground lg:px-4 lg:py-6">
        <div className="px-2.5">
          <Logo />
        </div>
        <nav aria-label="Main">
          <NavItems className="space-y-0.5" />
        </nav>
      </aside>

      {/* Top bar (below lg) */}
      <header className="sticky top-0 z-40 flex items-center justify-between gap-4 border-b border-rule bg-ground px-3 py-2.5 sm:px-8 lg:hidden">
        <Logo />
        <nav aria-label="Main">
          <NavItems className="flex gap-1" />
        </nav>
      </header>

      <main className="px-4 pt-8 pb-16 sm:px-8 lg:pt-10 lg:pr-10 lg:pl-[calc(15rem+2.5rem)]">
        <Outlet />
      </main>
    </div>
  )
}

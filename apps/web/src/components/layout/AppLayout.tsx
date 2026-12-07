// App shell: left sidebar with one entry per tab, page content on the right.

import { RiFlowChart, RiStackLine, type RemixiconComponentType } from "@remixicon/react"
import { NavLink, Outlet } from "react-router"

import { cx, focusRing } from "@/lib/utils"

const navigation: { name: string; to: string; icon: RemixiconComponentType }[] = [
  { name: "Workflows", to: "/workflows", icon: RiFlowChart },
  { name: "Components", to: "/components", icon: RiStackLine },
]

export function AppLayout() {
  return (
    <div className="flex min-h-screen">
      <aside className="flex w-56 shrink-0 flex-col border-r border-gray-200 bg-white px-3 py-4 dark:border-gray-800 dark:bg-gray-950">
        <div className="px-2 pb-6 text-sm font-semibold text-gray-900 dark:text-gray-50">workflow-lab</div>
        <nav aria-label="Main" className="flex flex-col gap-1">
          {navigation.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                cx(
                  "flex items-center gap-x-2.5 rounded-md px-2 py-1.5 text-sm font-medium transition",
                  isActive
                    ? "bg-gray-100 text-blue-600 dark:bg-gray-900 dark:text-blue-500"
                    : "text-gray-700 hover:bg-gray-100 hover:text-gray-900 dark:text-gray-400 hover:dark:bg-gray-900 hover:dark:text-gray-50",
                  focusRing,
                )
              }
            >
              <item.icon className="size-4 shrink-0" aria-hidden />
              {item.name}
            </NavLink>
          ))}
        </nav>
      </aside>
      <main className="min-w-0 flex-1 p-4 sm:p-6 lg:p-8">
        <Outlet />
      </main>
    </div>
  )
}

import { BarChart3, History, MessageSquare, Waypoints } from "lucide-react";
import { NavLink } from "react-router-dom";

const LINKS = [
  { to: "/", label: "AI Playground", icon: MessageSquare },
  { to: "/benchmarks", label: "Benchmark Arena", icon: BarChart3 },
  { to: "/history", label: "Execution History", icon: History },
];

export default function Sidebar() {
  return (
    <aside className="shrink-0 border-b border-line bg-panel p-3 md:w-56 md:border-r md:border-b-0">
      <div className="mb-3 flex items-center gap-2 px-2 font-semibold">
        <Waypoints className="size-5 text-accent" /> NeuroRoute AI
      </div>
      <nav className="flex gap-1 overflow-x-auto md:flex-col">
        {LINKS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              `flex items-center gap-2 rounded-md px-2 py-2 text-sm whitespace-nowrap ${
                isActive ? "bg-raised text-ink" : "text-muted hover:text-ink"
              }`
            }
          >
            <Icon className="size-4" /> {label}
          </NavLink>
        ))}
      </nav>
    </aside>
  );
}

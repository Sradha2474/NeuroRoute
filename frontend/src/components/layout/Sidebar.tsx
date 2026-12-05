import { BarChart3, History, MessageSquare, Waypoints } from "lucide-react";
import { NavLink } from "react-router-dom";

const LINKS = [
  { to: "/", label: "AI Playground", icon: MessageSquare },
  { to: "/benchmarks", label: "Benchmark Arena", icon: BarChart3 },
  { to: "/history", label: "Execution History", icon: History },
];

export default function Sidebar() {
  return (
    <aside className="shrink-0 border-b border-line bg-panel md:w-60 md:border-r md:border-b-0">
      <div className="flex items-center gap-2.5 border-b border-line px-4 py-3.5">
        <div className="flex size-7 items-center justify-center rounded-lg border border-accent/40 bg-accent/10">
          <Waypoints className="size-4 text-accent" />
        </div>
        <span className="text-sm font-semibold tracking-tight text-ink">NeuroRoute AI</span>
      </div>
      <nav className="flex gap-1 overflow-x-auto p-2 md:flex-col md:p-3">
        {LINKS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              `flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium whitespace-nowrap transition-colors ${
                isActive
                  ? "bg-accent/12 text-accent"
                  : "text-muted hover:bg-raised hover:text-ink"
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

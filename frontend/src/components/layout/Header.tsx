import { useCallback, useEffect, useState } from "react";
import { NavLink } from "react-router-dom";
import { getHealth, type HealthResponse } from "../../services/api";

interface HeaderProps {
  showNav?: boolean;
}

const NAV = [
  { to: "/", label: "Playground" },
  { to: "/benchmarks", label: "Benchmarks" },
  { to: "/history", label: "History" },
];

export default function Header({ showNav = false }: HeaderProps) {
  const [health, setHealth] = useState<HealthResponse | "offline" | null>(null);

  const check = useCallback(() => {
    getHealth()
      .then(setHealth)
      .catch(() => setHealth("offline"));
  }, []);

  useEffect(() => {
    check();
    const timer = setInterval(check, 15_000);
    return () => clearInterval(timer);
  }, [check]);

  const online = health !== null && health !== "offline";
  const label =
    health === null ? "Checking backend…" : online ? "Connected" : "Offline";

  return (
    <header className="flex flex-wrap items-center justify-between gap-3 border-b border-line bg-panel/75 px-4 py-3 backdrop-blur-md md:px-8">
      <div className="flex items-center gap-6">
        <span className="text-sm font-medium text-ink">NeuroRoute Workbench</span>
        {showNav && (
          <nav className="hidden items-center gap-1 sm:flex">
            {NAV.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                className={({ isActive }) =>
                  `rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                    isActive
                      ? "bg-raised text-ink"
                      : "text-muted hover:bg-raised/50 hover:text-ink"
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
        )}
      </div>
      <div className="flex items-center gap-2.5 text-xs">
        {online && (
          <span
            className={`rounded-full border px-2.5 py-0.5 font-medium ${
              health.mock_execution
                ? "border-warn/30 bg-warn/10 text-warn"
                : "border-good/30 bg-good/10 text-good"
            }`}
          >
            {health.mock_execution ? "Mock mode" : "Live mode"}
          </span>
        )}
        <button
          type="button"
          onClick={check}
          className="flex cursor-pointer items-center gap-2 rounded-full border border-line bg-canvas px-3 py-1 text-muted transition-colors hover:border-white/20 hover:text-ink"
        >
          <span
            className={`size-2 rounded-full ${online ? "bg-good" : health ? "bg-bad" : "bg-muted"}`}
          />
          {label}
        </button>
      </div>
    </header>
  );
}

import { useCallback, useEffect, useState } from "react";
import { getHealth, type HealthResponse } from "../../services/api";

export default function Header() {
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
    health === null ? "Checking backend…" : online ? "Backend connected" : "Backend offline";

  return (
    <header className="flex flex-wrap items-center justify-between gap-2 border-b border-line px-4 py-3 md:px-6">
      <span className="text-sm text-muted">Self-optimizing AI inference</span>
      <div className="flex items-center gap-3 text-xs">
        {online && health.mock_execution && (
          <span className="rounded border border-warn/40 px-2 py-0.5 text-warn">Mock mode</span>
        )}
        <button type="button" onClick={check} className="flex items-center gap-1.5 text-muted">
          <span
            className={`size-2 rounded-full ${online ? "bg-good" : health ? "bg-bad" : "bg-muted"}`}
          />
          {label}
        </button>
      </div>
    </header>
  );
}

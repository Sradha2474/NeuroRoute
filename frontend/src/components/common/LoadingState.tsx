import { LoaderCircle } from "lucide-react";

export default function LoadingState({ label = "Loading…" }: { label?: string }) {
  return (
    <div
      role="status"
      className="flex items-center gap-2.5 rounded-xl border border-line bg-panel px-4 py-3 text-sm text-muted"
    >
      <LoaderCircle className="size-4 animate-spin text-accent" /> {label}
    </div>
  );
}

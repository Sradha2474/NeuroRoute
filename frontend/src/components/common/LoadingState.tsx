import { LoaderCircle } from "lucide-react";

export default function LoadingState({ label = "Loading…" }: { label?: string }) {
  return (
    <div role="status" className="flex items-center gap-2 p-4 text-sm text-muted">
      <LoaderCircle className="size-4 animate-spin" /> {label}
    </div>
  );
}

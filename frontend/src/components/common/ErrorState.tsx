import { TriangleAlert } from "lucide-react";

export default function ErrorState({ message }: { message: string }) {
  return (
    <div
      role="alert"
      className="flex items-center gap-2.5 rounded-xl border border-bad/30 bg-bad/5 px-4 py-3 text-sm text-bad"
    >
      <TriangleAlert className="size-4 shrink-0" /> {message}
    </div>
  );
}

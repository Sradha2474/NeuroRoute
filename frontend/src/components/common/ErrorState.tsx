import { TriangleAlert } from "lucide-react";

export default function ErrorState({ message }: { message: string }) {
  return (
    <div role="alert" className="panel flex items-center gap-2 border-bad/40 text-sm text-bad">
      <TriangleAlert className="size-4 shrink-0" /> {message}
    </div>
  );
}

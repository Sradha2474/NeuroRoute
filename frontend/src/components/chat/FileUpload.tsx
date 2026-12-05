import { Paperclip, X } from "lucide-react";
import { useState, type ChangeEvent } from "react";
import { uploadFile } from "../../services/executionService";
import type { AttachmentRef } from "../../types/execution";
import { errorMessage } from "../../utils/formatters";

const MAX_ATTACHMENTS = 5;

interface Props {
  attachments: AttachmentRef[];
  onChange: (attachments: AttachmentRef[]) => void;
}

/** The backend is the authority on type and size validation. */
export default function FileUpload({ attachments, onChange }: Props) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleFile(event: ChangeEvent<HTMLInputElement>) {
    const input = event.target;
    const file = input.files?.[0];
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      const { file_id, kind, filename } = await uploadFile(file);
      onChange([...attachments, { file_id, kind, filename }]);
    } catch (cause) {
      setError(errorMessage(cause));
    } finally {
      setBusy(false);
      input.value = "";
    }
  }

  return (
    <div className="flex flex-wrap items-center gap-2 text-xs">
      <label className="flex cursor-pointer items-center gap-1.5 rounded-lg border border-line bg-canvas px-3 py-1.5 text-muted transition-colors focus-within:border-accent hover:border-white/20 hover:text-ink">
        <Paperclip className="size-3.5 text-accent" /> {busy ? "Uploading…" : "Attach PDF or image"}
        <input
          type="file"
          className="sr-only"
          accept=".pdf,.png,.jpg,.jpeg,.webp"
          disabled={busy || attachments.length >= MAX_ATTACHMENTS}
          onChange={handleFile}
        />
      </label>
      {attachments.map((item) => (
        <span
          key={item.file_id}
          className="flex items-center gap-1.5 rounded-full border border-accent/30 bg-accent/10 px-2.5 py-1 text-ink"
        >
          {item.filename}
          <button
            type="button"
            className="cursor-pointer text-muted hover:text-ink"
            aria-label={`Remove ${item.filename}`}
            onClick={() => onChange(attachments.filter((a) => a.file_id !== item.file_id))}
          >
            <X className="size-3" />
          </button>
        </span>
      ))}
      {error && <span className="text-bad">{error}</span>}
    </div>
  );
}

import { Paperclip, Plus, X } from "lucide-react";
import { useState, type ChangeEvent } from "react";
import { uploadFile } from "../../services/executionService";
import type { AttachmentRef } from "../../types/execution";
import { errorMessage } from "../../utils/formatters";

const MAX_ATTACHMENTS = 5;

interface Props {
  attachments: AttachmentRef[];
  recentFiles?: AttachmentRef[];
  onChange: (attachments: AttachmentRef[]) => void;
  onUploaded?: (attachment: AttachmentRef) => void;
}

/** The backend is the authority on type and size validation. */
export default function FileUpload({
  attachments,
  recentFiles = [],
  onChange,
  onUploaded,
}: Props) {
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
      const ref: AttachmentRef = { file_id, kind, filename };
      onChange([...attachments, ref]);
      onUploaded?.(ref);
    } catch (cause) {
      setError(errorMessage(cause));
    } finally {
      setBusy(false);
      input.value = "";
    }
  }

  const reusable = recentFiles.filter(
    (rf) => !attachments.some((a) => a.file_id === rf.file_id),
  );

  return (
    <div className="space-y-2 text-xs">
      <div className="flex flex-wrap items-center gap-2">
        <label className="flex cursor-pointer items-center gap-1.5 rounded-lg border border-line bg-canvas px-3 py-1.5 text-muted transition-colors focus-within:border-accent hover:border-white/20 hover:text-ink">
          <Paperclip className="size-3.5 text-accent" />{" "}
          {busy ? "Uploading…" : "Attach PDF or image"}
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

      {reusable.length > 0 && attachments.length < MAX_ATTACHMENTS && (
        <div className="flex flex-wrap items-center gap-1.5 text-[11px] text-muted">
          <span>Reuse:</span>
          {reusable.map((rf) => (
            <button
              key={rf.file_id}
              type="button"
              onClick={() => onChange([...attachments, rf])}
              className="flex cursor-pointer items-center gap-1 rounded-full border border-line bg-canvas px-2 py-0.5 text-muted transition-colors hover:border-accent/40 hover:text-ink"
            >
              <Plus className="size-3 text-accent" /> {rf.filename}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

import { Check, Copy } from "lucide-react";
import { useState, type ReactNode } from "react";

function renderInline(text: string): ReactNode[] {
  const parts: ReactNode[] = [];
  const regex = /(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;

  while ((match = regex.exec(text)) !== null) {
    if (match.index > lastIndex) {
      parts.push(text.slice(lastIndex, match.index));
    }
    const token = match[0];
    if (token.startsWith("**") && token.endsWith("**")) {
      parts.push(
        <strong key={match.index} className="font-semibold text-white">
          {token.slice(2, -2)}
        </strong>,
      );
    } else if (token.startsWith("`") && token.endsWith("`")) {
      parts.push(
        <code
          key={match.index}
          className="rounded border border-line bg-canvas px-1.5 py-0.5 font-mono text-[12px] text-accent"
        >
          {token.slice(1, -1)}
        </code>,
      );
    } else if (token.startsWith("*") && token.endsWith("*")) {
      parts.push(
        <em key={match.index} className="italic text-zinc-200">
          {token.slice(1, -1)}
        </em>,
      );
    }
    lastIndex = regex.lastIndex;
  }

  if (lastIndex < text.length) {
    parts.push(text.slice(lastIndex));
  }
  return parts;
}

function CodeBlock({ lang, code }: { lang: string; code: string }) {
  const [copied, setCopied] = useState(false);

  function copy() {
    navigator.clipboard?.writeText(code).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    });
  }

  return (
    <div className="my-2 overflow-hidden rounded-lg border border-line bg-canvas">
      <div className="flex items-center justify-between border-b border-line px-3 py-1.5 text-[11px] text-muted">
        <span className="font-mono">{lang || "code"}</span>
        <button
          type="button"
          onClick={copy}
          className="flex cursor-pointer items-center gap-1 text-muted hover:text-ink"
        >
          {copied ? <Check className="size-3 text-good" /> : <Copy className="size-3" />}
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <pre className="overflow-x-auto p-3 font-mono text-xs leading-relaxed text-zinc-200">
        <code>{code}</code>
      </pre>
    </div>
  );
}

function parseTableRow(line: string): string[] {
  return line
    .trim()
    .replace(/^\|/, "")
    .replace(/\|$/, "")
    .split("|")
    .map((cell) => cell.trim());
}

function isMarkdownTable(lines: string[]): boolean {
  return (
    lines.length >= 2 &&
    lines[0].includes("|") &&
    /^\s*\|?[\s:-]+\|[\s|:-]*$/.test(lines[1])
  );
}

function renderCellText(cell: string): ReactNode[] {
  const lines = cell.split(/<br\s*\/?>/gi);
  const out: ReactNode[] = [];
  lines.forEach((line, idx) => {
    if (idx > 0) out.push(<br key={`br-${idx}`} />);
    out.push(...renderInline(line));
  });
  return out;
}

function renderProseBlock(block: string, keyPrefix: string): ReactNode[] {
  const lines = block.split("\n");
  const nodes: ReactNode[] = [];
  let bulletBuf: string[] = [];
  let numBuf: string[] = [];
  let paraBuf: string[] = [];

  const flushPara = () => {
    if (!paraBuf.length) return;
    nodes.push(
      <p key={`${keyPrefix}-p-${nodes.length}`} className="whitespace-pre-wrap">
        {renderInline(paraBuf.join("\n"))}
      </p>,
    );
    paraBuf = [];
  };
  const flushBullets = () => {
    if (!bulletBuf.length) return;
    nodes.push(
      <ul key={`${keyPrefix}-ul-${nodes.length}`} className="list-disc space-y-1 pl-5 text-zinc-200">
        {bulletBuf.map((item, i) => (
          <li key={i}>{renderInline(item)}</li>
        ))}
      </ul>,
    );
    bulletBuf = [];
  };
  const flushNums = () => {
    if (!numBuf.length) return;
    nodes.push(
      <ol key={`${keyPrefix}-ol-${nodes.length}`} className="list-decimal space-y-1 pl-5 text-zinc-200">
        {numBuf.map((item, i) => (
          <li key={i}>{renderInline(item)}</li>
        ))}
      </ol>,
    );
    numBuf = [];
  };

  for (const line of lines) {
    if (/^\s*---+\s*$/.test(line)) {
      flushPara();
      flushBullets();
      flushNums();
      nodes.push(<hr key={`${keyPrefix}-hr-${nodes.length}`} className="my-2 border-line" />);
    } else if (/^#{1,4}\s+/.test(line)) {
      flushPara();
      flushBullets();
      flushNums();
      nodes.push(
        <h4 key={`${keyPrefix}-h-${nodes.length}`} className="pt-1 text-base font-semibold text-white">
          {renderInline(line.replace(/^#{1,4}\s+/, ""))}
        </h4>,
      );
    } else if (/^\s*[-*]\s+/.test(line)) {
      flushPara();
      flushNums();
      bulletBuf.push(line.replace(/^\s*[-*]\s+/, ""));
    } else if (/^\s*\d+\.\s+/.test(line)) {
      flushPara();
      flushBullets();
      numBuf.push(line.replace(/^\s*\d+\.\s+/, ""));
    } else {
      flushBullets();
      flushNums();
      paraBuf.push(line);
    }
  }
  flushPara();
  flushBullets();
  flushNums();
  return nodes;
}

/** Safe React Markdown renderer (never uses dangerouslySetInnerHTML). */
export default function MarkdownText({ text }: { text: string }) {
  const segments = text.split(/(```[\s\S]*?```)/g);

  return (
    <div className="space-y-2.5 text-[15px] leading-7 text-zinc-100">
      {segments.map((seg, segIdx) => {
        if (seg.startsWith("```") && seg.endsWith("```")) {
          const inner = seg.slice(3, -3);
          const firstNewline = inner.indexOf("\n");
          const lang = firstNewline === -1 ? "" : inner.slice(0, firstNewline).trim();
          const code = firstNewline === -1 ? inner : inner.slice(firstNewline + 1);
          return <CodeBlock key={segIdx} lang={lang} code={code} />;
        }

        const blocks = seg.trim().split(/\n{2,}/);
        return blocks.map((block, bIdx) => {
          const lines = block.split("\n");
          if (isMarkdownTable(lines)) {
            const headers = parseTableRow(lines[0]);
            const rows = lines.slice(2).map(parseTableRow);
            return (
              <div
                key={`${segIdx}-${bIdx}`}
                className="my-2 overflow-x-auto rounded-lg border border-line bg-canvas"
              >
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-line bg-raised text-muted">
                    <tr>
                      {headers.map((h, i) => (
                        <th key={i} className="px-3 py-2 font-medium text-ink">
                          {renderCellText(h)}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-line">
                    {rows.map((cells, rIdx) => (
                      <tr key={rIdx}>
                        {cells.map((cell, cIdx) => (
                          <td key={cIdx} className="px-3 py-2 text-zinc-200">
                            {renderCellText(cell)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            );
          }
          return renderProseBlock(block, `${segIdx}-${bIdx}`);
        });
      })}
    </div>
  );
}

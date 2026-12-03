import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export interface ComparisonDatum {
  label: string;
  /** null = not measured; no bar is drawn. */
  value: number | null;
}

export default function ComparisonChart({
  title,
  data,
}: {
  title: string;
  data: ComparisonDatum[];
}) {
  const hasData = data.some((d) => d.value !== null);
  return (
    <section className="panel">
      <h2 className="mb-3 text-sm font-medium">{title}</h2>
      {hasData ? (
        <div className="h-56">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data}>
              <CartesianGrid stroke="var(--color-line)" vertical={false} />
              <XAxis dataKey="label" stroke="var(--color-muted)" fontSize={12} />
              <YAxis stroke="var(--color-muted)" fontSize={12} />
              <Tooltip
                cursor={{ fill: "var(--color-raised)" }}
                contentStyle={{ background: "var(--color-panel)", borderColor: "var(--color-line)" }}
              />
              <Bar dataKey="value" name={title} fill="var(--color-accent)" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <div className="flex h-56 items-center justify-center text-sm text-muted">
          No measured results yet.
        </div>
      )}
    </section>
  );
}

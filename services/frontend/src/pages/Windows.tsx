import { Bar, BarChart, Brush, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useData } from "../data";
import { fmtDateTime, fmtNumber, isNum, rowsOf, shortTime } from "../api";
import { COLORS, ChartFrame, DataTable, Empty, Gate, Kpi, Panel, tooltipStyle } from "../components/ui";

export default function Windows() {
  const { windows } = useData().data;
  const loading = windows.status === "loading";
  const ok = windows.status === "ok";
  const rows = rowsOf(windows);
  const chrono = [...rows].reverse();
  const sum = (key: string) => rows.reduce((total, row) => total + (isNum(row[key]) ? row[key] : 0), 0);
  const value = (v: string) => (loading ? "…" : ok ? v : "Indisponible");
  const some = rows.length > 0;

  return (
    <>
      <div className="kpi-grid kpi-grid-4">
        <Kpi label="Fenêtres calculées" value={value(fmtNumber(rows.length))} />
        <Kpi label="Observations agrégées" value={value(some ? fmtNumber(sum("observation_count")) : "Indisponible")} />
        <Kpi label="WTMP valides" value={value(some ? fmtNumber(sum("valid_wtmp_count")) : "Indisponible")} />
        <Kpi label="WTMP manquants" value={value(some ? fmtNumber(sum("missing_wtmp_count")) : "Indisponible")} />
      </div>

      <Panel title="Température par fenêtre" subtitle="Moyenne, minimum et maximum de WTMP pour chaque fenêtre de la bouée 42001.">
        <Gate resource={windows} unavailableTitle="Fenêtres statistiques indisponibles">
          {() =>
            some ? (
              <ChartFrame height={360}>
                <ResponsiveContainer>
                  <LineChart data={chrono}>
                    <CartesianGrid stroke={COLORS.grid} vertical={false} />
                    <XAxis dataKey="window_start" tickLine={false} axisLine={false} minTickGap={50} tickFormatter={shortTime} tick={{ fontSize: 11 }} />
                    <YAxis tickLine={false} axisLine={false} width={48} domain={["auto", "auto"]} unit="°" />
                    <Tooltip {...tooltipStyle} labelFormatter={(v) => fmtDateTime(v)} formatter={(v) => `${fmtNumber(v, 2)} °C`} />
                    <Legend />
                    <Line isAnimationActive={false} dataKey="max_wtmp_c" name="Maximum" stroke={COLORS.coral} strokeWidth={1.5} dot={false} connectNulls={false} />
                    <Line isAnimationActive={false} dataKey="mean_wtmp_c" name="Moyenne" stroke={COLORS.navy} strokeWidth={2.5} dot={false} connectNulls={false} />
                    <Line isAnimationActive={false} dataKey="min_wtmp_c" name="Minimum" stroke={COLORS.sky} strokeWidth={1.5} dot={false} connectNulls={false} />
                    {chrono.length > 20 && <Brush dataKey="window_start" height={24} stroke={COLORS.navy} tickFormatter={shortTime} />}
                  </LineChart>
                </ResponsiveContainer>
              </ChartFrame>
            ) : (
              <Empty>Aucune fenêtre statistique calculée pour le moment.</Empty>
            )
          }
        </Gate>
      </Panel>

      <Panel title="Mesures par fenêtre" subtitle="Relevés WTMP valides et manquants.">
        <Gate resource={windows} unavailableTitle="Fenêtres statistiques indisponibles">
          {() =>
            some ? (
              <ChartFrame height={260}>
                <ResponsiveContainer>
                  <BarChart data={chrono}>
                    <CartesianGrid stroke={COLORS.grid} vertical={false} />
                    <XAxis dataKey="window_start" tickLine={false} axisLine={false} minTickGap={50} tickFormatter={shortTime} tick={{ fontSize: 11 }} />
                    <YAxis tickLine={false} axisLine={false} width={40} allowDecimals={false} />
                    <Tooltip {...tooltipStyle} labelFormatter={(v) => fmtDateTime(v)} />
                    <Legend />
                    <Bar isAnimationActive={false} dataKey="valid_wtmp_count" name="WTMP valides" stackId="a" fill={COLORS.navy} />
                    <Bar isAnimationActive={false} dataKey="missing_wtmp_count" name="WTMP manquants" stackId="a" fill={COLORS.coral} radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </ChartFrame>
            ) : (
              <Empty>Aucune fenêtre statistique calculée pour le moment.</Empty>
            )
          }
        </Gate>
      </Panel>

      <Panel title="Détail des fenêtres">
        <Gate resource={windows} unavailableTitle="Fenêtres statistiques indisponibles">
          {() => <DataTable rows={rows} emptyLabel="Aucune fenêtre statistique calculée pour le moment." />}
        </Gate>
      </Panel>
    </>
  );
}

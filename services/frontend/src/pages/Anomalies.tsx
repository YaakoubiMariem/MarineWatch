import { Bar, BarChart, CartesianGrid, Cell, ComposedChart, Legend, Line, ReferenceLine, ResponsiveContainer, Scatter, Tooltip, XAxis, YAxis } from "recharts";
import { useState } from "react";
import { useData } from "../data";
import { fmtDateTime, fmtNumber, isNum, rowsOf, shortTime } from "../api";
import { COLORS, ChartFrame, DataTable, Empty, Gate, Kpi, Note, Panel, tooltipStyle } from "../components/ui";

export default function Anomalies() {
  const { anomalies, historicalAnomalies } = useData().data;
  const [period, setPeriod] = useState<"historical" | "live">("historical");
  const resource = period === "historical" ? historicalAnomalies : anomalies;
  const loading = resource.status === "loading";
  const ok = resource.status === "ok";
  const rows = rowsOf(resource);
  const chrono = [...rows].reverse();
  const types = Object.entries(period === "historical" && resource.status === "ok"
    ? (resource.data.types ?? {}) as Record<string, number>
    : rows.reduce<Record<string, number>>((acc, row) => ({ ...acc, [String(row.anomaly_type)]: (acc[String(row.anomaly_type)] ?? 0) + 1 }), {}));
  const zs = rows.map((row) => row.z_score).filter(isNum);
  const maxZ = period === "historical" && resource.status === "ok" ? resource.data.max_abs_z : zs.length ? Math.max(...zs.map(Math.abs)) : null;
  const total = period === "historical" && resource.status === "ok" ? resource.data.total : rows.length;
  const axisTime = period === "historical" ? (value: unknown) => String(value).slice(0, 10) : shortTime;
  const value = (v: string) => (loading ? "…" : ok ? v : "Indisponible");

  return (
    <>
      <div className="period-picker" aria-label="Période des anomalies">
        <button type="button" className={period === "historical" ? "btn-primary btn-sm" : "btn-ghost btn-sm"} aria-pressed={period === "historical"} onClick={() => setPeriod("historical")}>Archives 2000–2004</button>
        <button type="button" className={period === "live" ? "btn-primary btn-sm" : "btn-ghost btn-sm"} aria-pressed={period === "live"} onClick={() => setPeriod("live")}>Temps réel</button>
      </div>
      <Note>{period === "historical" ? "Analyse des archives NOAA 42001 de 2000 à 2004. Les graphiques et le journal affichent les 500 dernières alertes au maximum. Les compteurs portent sur toute la période." : "Alertes issues du flux NOAA réel. Les données simulées sont présentées dans leur espace dédié."}</Note>
      <div className="kpi-grid kpi-grid-4">
        <Kpi label="Alertes statistiques" value={value(fmtNumber(total))} />
        <Kpi label="Types d'anomalie" value={value(fmtNumber(types.length))} />
        <Kpi label="Z-score maximal (absolu)" value={value(isNum(maxZ) ? fmtNumber(maxZ, 2) : "Non calculable")} />
        <Kpi label="Dernière alerte" value={value(rows.length ? fmtDateTime(rows[0].observation_timestamp) : "Indisponible")} hint={ok && !rows.length ? "Aucune alerte enregistrée" : undefined} />
      </div>
      <Note>Une alerte est un écart statistique sur la température de l'eau (WTMP) ; elle ne prouve pas une anomalie écologique.</Note>

      <Panel title="Température observée et moyenne glissante" subtitle="Chaque point est une alerte WTMP de la bouée 42001.">
        <Gate resource={resource} unavailableTitle="Détection d'anomalies indisponible">
          {() =>
            chrono.length ? (
              <ChartFrame height={340}>
                <ResponsiveContainer>
                  <ComposedChart data={chrono}>
                    <CartesianGrid stroke={COLORS.grid} vertical={false} />
                    <XAxis dataKey="observation_timestamp" tickLine={false} axisLine={false} minTickGap={50} tickFormatter={axisTime} tick={{ fontSize: 11 }} />
                    <YAxis tickLine={false} axisLine={false} width={48} domain={["auto", "auto"]} unit="°" />
                    <Tooltip {...tooltipStyle} labelFormatter={(v) => fmtDateTime(v)} formatter={(v) => `${fmtNumber(v, 2)} °C`} />
                    <Legend />
                    <Line isAnimationActive={false} dataKey="rolling_mean" name="Moyenne glissante" stroke={COLORS.navy} strokeWidth={2} dot={false} connectNulls={false} />
                    <Scatter isAnimationActive={false} dataKey="temperature" name="Température en alerte" fill={COLORS.coral} />
                  </ComposedChart>
                </ResponsiveContainer>
              </ChartFrame>
            ) : (
              <Empty>Aucune alerte WTMP enregistrée pour le moment.</Empty>
            )
          }
        </Gate>
      </Panel>

      <div className="grid-2-1">
        <Panel title="Z-score de chaque alerte">
          <Gate resource={resource} unavailableTitle="Détection d'anomalies indisponible">
            {() =>
              chrono.some((row) => isNum(row.z_score)) ? (
                <ChartFrame height={280}>
                  <ResponsiveContainer>
                    <BarChart data={chrono}>
                      <CartesianGrid stroke={COLORS.grid} vertical={false} />
                      <XAxis dataKey="observation_timestamp" tickLine={false} axisLine={false} minTickGap={50} tickFormatter={axisTime} tick={{ fontSize: 11 }} />
                      <YAxis tickLine={false} axisLine={false} width={40} />
                      <Tooltip {...tooltipStyle} labelFormatter={(v) => fmtDateTime(v)} formatter={(v) => fmtNumber(v, 2)} />
                      <ReferenceLine y={0} stroke={COLORS.muted} />
                      <Bar isAnimationActive={false} dataKey="z_score" name="Z-score">
                        {chrono.map((row, index) => <Cell key={index} fill={isNum(row.z_score) && row.z_score < 0 ? COLORS.blue : COLORS.coral} />)}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </ChartFrame>
              ) : (
                <Empty>Aucun z-score disponible.</Empty>
              )
            }
          </Gate>
        </Panel>
        <Panel title="Répartition par type">
          <Gate resource={resource} unavailableTitle="Détection d'anomalies indisponible">
            {() =>
              types.length ? (
                <ul className="status-list">
                  {types.map(([type, count]) => (
                    <li className="status-row" key={type}><span>{type}</span><strong>{fmtNumber(count)}</strong></li>
                  ))}
                </ul>
              ) : (
                <Empty>Aucune alerte enregistrée.</Empty>
              )
            }
          </Gate>
        </Panel>
      </div>

      <Panel title="Journal des alertes">
        <Gate resource={resource} unavailableTitle="Détection d'anomalies indisponible">
          {() => <DataTable rows={rows} emptyLabel="Aucune alerte WTMP enregistrée pour le moment." />}
        </Gate>
      </Panel>
    </>
  );
}

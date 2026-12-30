import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { FlaskConical } from "lucide-react";
import { useData } from "../data";
import { fmtDateTime, fmtNumber, ndbc, rowsOf, shortTime, type Json } from "../api";
import { ChartFrame, DataTable, Empty, Gate, Kpi, Panel, tooltipStyle } from "../components/ui";

const SIM = "#b4541a";

export default function Simulation() {
  const { simulation, simWindows, simAlerts } = useData().data;
  const loading = simulation.status === "loading";
  const ok = simulation.status === "ok";
  const rows = rowsOf(simulation);
  const series = rows
    .map((row) => {
      const payload: Json = row.payload ?? {};
      return { t: row.observed_at as string, sequence: payload.sequence, WTMP: ndbc(payload.WTMP), WSPD: ndbc(payload.WSPD) };
    })
    .sort((a, b) => String(a.t).localeCompare(String(b.t)));
  const last = series[series.length - 1];
  const value = (v: string) => (loading ? "…" : ok ? v : "Indisponible");

  return (
    <div className="sim-zone">
      <div className="sim-banner" role="note">
        <FlaskConical size={22} />
        <div>
          <strong>Données simulées · isolées des observations réelles</strong>
          <p>Topic Kafka <code>noaa-42001-simulated</code> → keyspace Cassandra <code>marinewatch_simulation</code>. Ces événements ne sont pas des observations NDBC.</p>
        </div>
      </div>

      <div className="kpi-grid kpi-grid-3">
        <Kpi tone="sim" label="Événements simulés servis" value={value(fmtNumber(rows.length))} hint="100 au maximum par lecture" />
        <Kpi tone="sim" label="Dernier événement simulé" value={value(last ? fmtDateTime(last.t) : "Indisponible")} />
        <Kpi tone="sim" label="Dernier WTMP simulé" value={value(last && last.WTMP !== null ? `${fmtNumber(last.WTMP, 1)} °C` : "Indisponible")} />
      </div>

      <Panel className="panel-sim" title="Valeurs simulées dans le temps">
        <Gate resource={simulation} unavailableTitle="Bac à sable simulé indisponible">
          {() =>
            series.length ? (
              <ChartFrame height={300}>
                <ResponsiveContainer>
                  <LineChart data={series}>
                    <CartesianGrid stroke="#f0e2d6" vertical={false} />
                    <XAxis dataKey="t" tickLine={false} axisLine={false} minTickGap={50} tickFormatter={shortTime} tick={{ fontSize: 11 }} />
                    <YAxis tickLine={false} axisLine={false} width={44} domain={["auto", "auto"]} />
                    <Tooltip {...tooltipStyle} labelFormatter={(v) => `${fmtDateTime(v)} · simulé`} formatter={(v) => fmtNumber(v, 1)} />
                    <Legend />
                    <Line isAnimationActive={false} type="stepAfter" dataKey="WTMP" name="WTMP simulé (°C)" stroke={SIM} strokeWidth={2} strokeDasharray="6 4" dot={false} />
                    <Line isAnimationActive={false} type="stepAfter" dataKey="WSPD" name="WSPD simulé (m/s)" stroke="#d9a066" strokeWidth={2} strokeDasharray="2 4" dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </ChartFrame>
            ) : (
              <Empty>Aucun événement simulé servi ; activez le profil Compose « simulation » après validation du déploiement.</Empty>
            )
          }
        </Gate>
      </Panel>

      <Panel className="panel-sim" title="Événements simulés">
        <Gate resource={simulation} unavailableTitle="Bac à sable simulé indisponible">
          {() => <DataTable rows={rows} emptyLabel="Aucun événement simulé servi ; activez le profil Compose « simulation » après validation du déploiement." />}
        </Gate>
      </Panel>

      <Panel className="panel-sim" title="Fenêtres de 30 s calculées par Spark (simulation)">
        <Gate resource={simWindows} unavailableTitle="Données simulées indisponibles">
          {() => <DataTable rows={rowsOf(simWindows)} emptyLabel="Aucune fenêtre simulée pour le moment." />}
        </Gate>
      </Panel>

      <Panel className="panel-sim" title="Alertes simulées">
        <Gate resource={simAlerts} unavailableTitle="Données simulées indisponibles">
          {() => <DataTable rows={rowsOf(simAlerts)} emptyLabel="Aucune alerte simulée pour le moment." />}
        </Gate>
      </Panel>
    </div>
  );
}

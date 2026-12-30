import { Link } from "react-router-dom";
import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AlertTriangle, Database, Fish, Radio, Thermometer } from "lucide-react";
import { useData } from "../data";
import { fmtBytes, fmtDateTime, fmtNumber, rowsOf, type Json, type Resource } from "../api";
import { Badge, COLORS, ChartFrame, Empty, Gate, Kpi, KeyValue, Note, Panel, tooltipStyle } from "../components/ui";
import GulfMap from "../components/GulfMap";

function StatusRow({ label, resource, ok, okLabel = "Disponible", koLabel = "Indisponible" }: { label: string; resource: Resource; ok?: boolean; okLabel?: string; koLabel?: string }) {
  const loading = resource.status === "loading";
  const good = resource.status === "ok" && (ok ?? true);
  return (
    <li className="status-row">
      <span>{label}</span>
      {loading ? <Badge tone="neutral">Lecture…</Badge> : good ? <Badge tone="good">{okLabel}</Badge> : <Badge tone="bad">{koLabel}</Badge>}
    </li>
  );
}

export default function Overview() {
  const { data } = useData();
  const { summary, analytics, stream, anomalies, historicalAnomalies, windows, simulation, live } = data;
  const loading = analytics.status === "loading";
  const batch: Json = analytics.status === "ok" ? analytics.data.data ?? {} : {};
  const obis: Json = batch.obis ?? {};
  const noaa: Json = batch.noaa ?? {};
  const kafkaConnected = stream.status === "ok" && stream.data.kafka?.connected === true;
  const pending = (resource: Resource, value: string) => (resource.status === "loading" ? "…" : value);

  return (
    <>
      {analytics.status === "unavailable" && (
        <div className="state state-warn" role="status">
          <AlertTriangle size={20} />
          <div>
            <strong>Les indicateurs batch ne sont pas encore servis par Cassandra.</strong>
            <p>Exécutez le job batch après validation du déploiement. Détail : {analytics.detail}</p>
          </div>
        </div>
      )}

      <div className="kpi-grid kpi-grid-5">
        <Kpi label="Observations OBIS Silver" value={loading ? "…" : fmtNumber(obis.observations)} icon={<Fish size={18} />} />
        <Kpi label="Espèces distinctes" value={loading ? "…" : fmtNumber(obis.distinct_species)} icon={<Fish size={18} />} />
        <Kpi label="Mesures NOAA historiques" value={loading ? "…" : fmtNumber(noaa.historical_rows)} icon={<Thermometer size={18} />} />
        <Kpi
          label="Alertes NOAA historiques"
          value={pending(historicalAnomalies, historicalAnomalies.status === "ok" ? fmtNumber(historicalAnomalies.data.total) : "Indisponible")}
          hint={<Link to="/dashboard/anomalies">Archives 2000–2004 →</Link>}
          icon={<AlertTriangle size={18} />}
        />
        <Kpi
          label="Alertes NOAA temps réel"
          value={pending(anomalies, anomalies.status === "ok" ? fmtNumber(rowsOf(anomalies).length) : "Indisponible")}
          hint="Dernières alertes enregistrées, 500 au maximum"
          icon={<AlertTriangle size={18} />}
        />
        <Kpi
          label="Kafka réel"
          value={pending(stream, kafkaConnected ? "Connecté" : "Indisponible")}
          tone={stream.status === "loading" ? "default" : kafkaConnected ? "good" : "bad"}
          icon={<Radio size={18} />}
        />
      </div>
      {analytics.status === "ok" && analytics.data.updated_at && (
        <Note>Dernière écriture Cassandra batch : {fmtDateTime(analytics.data.updated_at)}</Note>
      )}
      <Note>Les comptes d'observations ne mesurent pas la taille des populations ; une alerte ne prouve pas une anomalie écologique.</Note>

      <div className="grid-2">
        <Panel title="Observations OBIS par année" aside={<Link className="link-more" to="/dashboard/biodiversite">Biodiversité →</Link>}>
          <Gate resource={analytics} unavailableTitle="Indicateurs OBIS batch indisponibles">
            {() =>
              Array.isArray(obis.by_year) && obis.by_year.length > 0 ? (
                <ChartFrame height={260}>
                  <ResponsiveContainer>
                    <BarChart data={obis.by_year}>
                      <CartesianGrid stroke={COLORS.grid} vertical={false} />
                      <XAxis dataKey="obs_year" tickLine={false} axisLine={false} />
                      <YAxis tickLine={false} axisLine={false} width={64} tickFormatter={(v) => fmtNumber(v)} />
                      <Tooltip {...tooltipStyle} formatter={(v) => fmtNumber(v)} />
                      <Bar isAnimationActive={false} dataKey="observations" name="Observations" fill={COLORS.navy} radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </ChartFrame>
              ) : (
                <Empty>Indicateurs OBIS batch indisponibles.</Empty>
              )
            }
          </Gate>
        </Panel>
        <Panel title="Température de l'eau (WTMP) · moyenne journalière" aside={<Link className="link-more" to="/dashboard/environnement">Environnement →</Link>}>
          <Gate resource={analytics} unavailableTitle="Indicateurs NOAA batch indisponibles">
            {() =>
              Array.isArray(noaa.daily) && noaa.daily.length > 0 ? (
                <ChartFrame height={260}>
                  <ResponsiveContainer>
                    <AreaChart data={noaa.daily}>
                      <defs>
                        <linearGradient id="wtmpFill" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="0%" stopColor={COLORS.blue} stopOpacity={0.35} />
                          <stop offset="100%" stopColor={COLORS.blue} stopOpacity={0} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid stroke={COLORS.grid} vertical={false} />
                      <XAxis dataKey="date" tickLine={false} axisLine={false} minTickGap={60} />
                      <YAxis tickLine={false} axisLine={false} width={44} domain={["auto", "auto"]} unit="°" />
                      <Tooltip {...tooltipStyle} formatter={(v) => `${fmtNumber(v, 2)} °C`} />
                      <Area isAnimationActive={false} dataKey="mean_wtmp_c" name="WTMP moyen" stroke={COLORS.navy} strokeWidth={1.5} fill="url(#wtmpFill)" dot={false} connectNulls={false} />
                    </AreaChart>
                  </ResponsiveContainer>
                </ChartFrame>
              ) : (
                <Empty>Série journalière NOAA indisponible.</Empty>
              )
            }
          </Gate>
        </Panel>
      </div>

      <div className="grid-2-1">
        <Panel title="Répartition géographique des observations" subtitle="Grille spatiale OBIS calculée par le batch.">
          <Gate resource={analytics} unavailableTitle="Grille spatiale indisponible">
            {() => <GulfMap grid={Array.isArray(obis.spatial_grid) ? obis.spatial_grid : []} height={360} />}
          </Gate>
        </Panel>
        <Panel title="État de la plateforme">
          <ul className="status-list">
            <StatusRow label="API d'acquisition" resource={summary} ok={summary.status === "ok" && !!summary.data.acquisition && Object.keys(summary.data.acquisition).length > 0} />
            <StatusRow label="Indicateurs batch (Cassandra)" resource={analytics} />
            <StatusRow label="Kafka" resource={stream} ok={kafkaConnected} okLabel="Connecté" />
            <StatusRow label="Observations temps réel" resource={live} />
            <StatusRow label="Fenêtres statistiques" resource={windows} />
            <StatusRow label="Détection d'anomalies" resource={anomalies} />
            <StatusRow label="Bac à sable simulé" resource={simulation} />
          </ul>
        </Panel>
      </div>

      <Panel title="Périmètre et acquisition" aside={<Database size={18} color={COLORS.navy} />}>
        <Gate resource={summary} unavailableTitle="Résumé d'acquisition indisponible">
          {(value) => (
            <div className="grid-2">
              <div>
                <h3 className="sub-title">Périmètre de l'étude</h3>
                <KeyValue data={value.scope ?? {}} />
                <h3 className="sub-title">Stockage brut</h3>
                <KeyValue
                  data={{
                    "Volume brut acquis": value.acquisition && Object.keys(value.acquisition).length ? fmtBytes(value.total_raw_bytes) : "Indisponible",
                    "Rapport qualité disponible": value.quality_report_available,
                    "Racine des données": value.raw_root,
                  }}
                />
              </div>
              <div>
                <h3 className="sub-title">Validation de l'acquisition</h3>
                <KeyValue data={value.acquisition ?? {}} />
              </div>
            </div>
          )}
        </Gate>
      </Panel>
    </>
  );
}

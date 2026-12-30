import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useData } from "../data";
import { fmtDateTime, fmtNumber, ndbc, rowsOf, shortTime, type Json } from "../api";
import { Badge, COLORS, ChartFrame, DataTable, Empty, Gate, Kpi, KeyValue, Note, Panel, tooltipStyle } from "../components/ui";

function LiveChart({ data, lines, unit }: { data: Json[]; lines: { key: string; name: string; color: string }[]; unit: string }) {
  const hasValues = data.some((row) => lines.some((line) => row[line.key] !== null));
  if (!hasValues) return <Empty>Aucune valeur valide reçue pour cette mesure (codée « MM » par NDBC).</Empty>;
  return (
    <ChartFrame height={250}>
      <ResponsiveContainer>
        <LineChart data={data}>
          <CartesianGrid stroke={COLORS.grid} vertical={false} />
          <XAxis dataKey="t" tickLine={false} axisLine={false} minTickGap={50} tickFormatter={shortTime} tick={{ fontSize: 11 }} />
          <YAxis tickLine={false} axisLine={false} width={52} domain={["auto", "auto"]} />
          <Tooltip {...tooltipStyle} labelFormatter={(v) => fmtDateTime(v)} formatter={(v) => `${fmtNumber(v, 1)} ${unit}`} />
          {lines.length > 1 && <Legend />}
          {lines.map((line) => (
            <Line isAnimationActive={false} key={line.key} dataKey={line.key} name={line.name} stroke={line.color} strokeWidth={2} dot={false} connectNulls={false} />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}

export default function Streaming() {
  const { stream, live } = useData().data;
  const loading = stream.status === "loading";
  const info: Json = stream.status === "ok" ? stream.data : {};
  const producer: Json = info.producer ?? {};
  const consumer: Json = info.consumer ?? {};
  const kafka: Json = info.kafka ?? {};
  const latest: Json | null = info.latest_observation?.payload ?? null;
  const topics: string[] = Array.isArray(kafka.topics) ? kafka.topics : [];
  const liveRows = rowsOf(live);
  const series = [...liveRows].reverse().map((row) => {
    const payload: Json = row.payload ?? {};
    return {
      t: payload.timestamp ?? row.observed_at,
      WTMP: ndbc(payload.WTMP),
      ATMP: ndbc(payload.ATMP),
      WSPD: ndbc(payload.WSPD),
      GST: ndbc(payload.GST),
      PRES: ndbc(payload.PRES),
    };
  });
  const text = (value: unknown) => (loading ? "…" : typeof value === "string" && value ? fmtDateTime(value) : "Indisponible");

  return (
    <>
      <div className="kpi-grid kpi-grid-4">
        <Kpi label="Dernière observation" value={text(latest?.timestamp)} />
        <Kpi label="Dernier relevé reçu" value={text(consumer.last_observed_at)} />
        <Kpi label="Messages Cassandra" value={loading ? "…" : stream.status === "ok" ? fmtNumber(info.messages_committed) : "Indisponible"} hint="Depuis le démarrage du consommateur" />
        <Kpi
          label="État producteur"
          value={loading ? "…" : producer.last_successful_poll_at ? "OK" : "Inconnu"}
          tone={loading ? "default" : producer.last_successful_poll_at ? "good" : "bad"}
          hint={producer.last_successful_poll_at ? `Dernier appel réussi : ${fmtDateTime(producer.last_successful_poll_at)}` : undefined}
        />
      </div>
      <Note>La source temps réel est un fichier NDBC roulant interrogé périodiquement, pas un capteur push.</Note>

      <div className="grid-3">
        <Panel title="Kafka" aside={loading ? <Badge tone="neutral">Lecture…</Badge> : kafka.connected ? <Badge tone="good">Connecté</Badge> : <Badge tone="bad">Indisponible</Badge>}>
          <Gate resource={stream} unavailableTitle="État du streaming indisponible">
            {() =>
              kafka.connected ? (
                topics.length ? (
                  <ul className="chips">{topics.map((topic) => <li key={topic} className={topic.includes("simulated") ? "chip chip-sim" : "chip"}>{topic}</li>)}</ul>
                ) : (
                  <Empty>Aucun topic déclaré.</Empty>
                )
              ) : (
                <Empty>Kafka n'est pas joignable. {kafka.detail ? `Détail : ${kafka.detail}` : ""}</Empty>
              )
            }
          </Gate>
        </Panel>
        <Panel title="Producteur NDBC">
          <Gate resource={stream} unavailableTitle="État du producteur indisponible">
            {() => (Object.keys(producer).length ? <KeyValue data={producer} /> : <Empty>Aucun état publié par le producteur.</Empty>)}
          </Gate>
        </Panel>
        <Panel title="Consommateur Cassandra">
          <Gate resource={stream} unavailableTitle="État du consommateur indisponible">
            {() => (Object.keys(consumer).length ? <KeyValue data={consumer} /> : <Empty>Aucun état publié par le consommateur.</Empty>)}
          </Gate>
        </Panel>
      </div>

      <Panel title="Mesures en direct · bouée 42001" subtitle="Observations Kafka persistées dans Cassandra (100 plus récentes).">
        <Gate resource={live} unavailableTitle="Observations temps réel indisponibles">
          {() =>
            series.length ? (
              <div className="grid-2">
                <div>
                  <h3 className="sub-title">Température de l'eau et de l'air (°C)</h3>
                  <LiveChart data={series} unit="°C" lines={[{ key: "WTMP", name: "Eau (WTMP)", color: COLORS.navy }, { key: "ATMP", name: "Air (ATMP)", color: COLORS.coral }]} />
                </div>
                <div>
                  <h3 className="sub-title">Vent : vitesse et rafales (m/s)</h3>
                  <LiveChart data={series} unit="m/s" lines={[{ key: "WSPD", name: "Vitesse (WSPD)", color: COLORS.teal }, { key: "GST", name: "Rafales (GST)", color: COLORS.sky }]} />
                </div>
                <div>
                  <h3 className="sub-title">Pression atmosphérique (hPa)</h3>
                  <LiveChart data={series} unit="hPa" lines={[{ key: "PRES", name: "Pression (PRES)", color: COLORS.blue }]} />
                </div>
                <div>
                  <h3 className="sub-title">Dernière observation reçue</h3>
                  {latest ? <KeyValue data={latest} /> : <Empty>Aucune observation reçue pour le moment.</Empty>}
                </div>
              </div>
            ) : (
              <Empty>Aucune observation temps réel enregistrée pour le moment.</Empty>
            )
          }
        </Gate>
      </Panel>

      <Panel title="Observations reçues" subtitle="Valeurs brutes NDBC ; « MM » signifie mesure manquante.">
        <Gate resource={live} unavailableTitle="Observations temps réel indisponibles">
          {() => <DataTable rows={liveRows.map((row) => row.payload ?? {})} emptyLabel="Aucune observation temps réel enregistrée pour le moment." />}
        </Gate>
      </Panel>
    </>
  );
}

import { useData } from "../data";
import { fmtBytes, fmtDateTime, type Json } from "../api";
import { Badge, Empty, Gate, Kpi, KeyValue, Note, Panel } from "../components/ui";

export default function Quality() {
  const { analytics, summary } = useData().data;
  const quality: Json = analytics.status === "ok" ? analytics.data.data?.quality ?? {} : {};
  const numbers = Object.entries(quality).filter(([, value]) => typeof value === "number").slice(0, 4) as [string, number][];

  return (
    <>
      {numbers.length > 0 && (
        <div className={`kpi-grid kpi-grid-${Math.min(4, Math.max(3, numbers.length))}`}>
          {numbers.map(([key, value]) => (
            <Kpi key={key} label={key} value={value.toLocaleString("fr-FR", { maximumFractionDigits: 4 })} />
          ))}
        </div>
      )}

      <Panel title="Qualité des données batch" subtitle="Indicateurs produits par le traitement batch et servis par Cassandra.">
        <Gate resource={analytics} unavailableTitle="Indicateurs de qualité indisponibles">
          {(value) =>
            Object.keys(quality).length ? (
              <>
                <KeyValue data={quality} />
                {value.updated_at && <Note>Dernière écriture Cassandra batch : {fmtDateTime(value.updated_at)}</Note>}
              </>
            ) : (
              <Empty>Le batch n'a pas encore publié d'indicateurs de qualité.</Empty>
            )
          }
        </Gate>
      </Panel>

      <Panel title="Validation de l'acquisition" subtitle="Rapport de validation des données brutes téléchargées.">
        <Gate resource={summary} unavailableTitle="Rapport d'acquisition indisponible">
          {(value) => {
            const acquisition: Json = value.acquisition ?? {};
            const present = Object.keys(acquisition).length > 0;
            return (
              <>
                <ul className="status-list status-list-inline">
                  <li className="status-row">
                    <span>Rapport qualité (data_quality_report.md)</span>
                    {value.quality_report_available ? <Badge tone="good">Présent</Badge> : <Badge tone="bad">Absent</Badge>}
                  </li>
                  <li className="status-row">
                    <span>Volume brut acquis</span>
                    <strong>{present ? fmtBytes(value.total_raw_bytes) : "Indisponible"}</strong>
                  </li>
                </ul>
                {present ? <KeyValue data={acquisition} /> : <Empty>Le rapport de validation de l'acquisition est vide ou absent.</Empty>}
              </>
            );
          }}
        </Gate>
      </Panel>
    </>
  );
}

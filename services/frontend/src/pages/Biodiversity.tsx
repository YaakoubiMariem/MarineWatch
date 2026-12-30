import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useData } from "../data";
import { fmtNumber, isNum, type Json } from "../api";
import { COLORS, ChartFrame, DataTable, Empty, Gate, Kpi, Note, Panel, tooltipStyle } from "../components/ui";
import GulfMap from "../components/GulfMap";

/** Repère, sans supposer le nom des colonnes, un libellé et une mesure pour le graphique. */
function pickColumns(rows: Json[]): { label: string; value: string } | null {
  if (rows.length === 0) return null;
  const keys = Object.keys(rows[0]);
  const label = keys.find((key) => typeof rows[0][key] === "string");
  const value = keys.find((key) => isNum(rows[0][key]));
  return label && value ? { label, value } : null;
}

export default function Biodiversity() {
  const { analytics } = useData().data;
  const loading = analytics.status === "loading";
  const obis: Json = analytics.status === "ok" ? analytics.data.data?.obis ?? {} : {};
  const byYear: Json[] = Array.isArray(obis.by_year) ? obis.by_year : [];
  const top: Json[] = Array.isArray(obis.top_species) ? obis.top_species : [];
  const grid: Json[] = Array.isArray(obis.spatial_grid) ? obis.spatial_grid : [];
  const cols = pickColumns(top);

  return (
    <>
      <div className="kpi-grid kpi-grid-4">
        <Kpi label="Observations OBIS Silver" value={loading ? "…" : fmtNumber(obis.observations)} />
        <Kpi label="Espèces distinctes" value={loading ? "…" : fmtNumber(obis.distinct_species)} />
        <Kpi label="Années couvertes" value={loading ? "…" : byYear.length ? fmtNumber(byYear.length) : "Indisponible"} />
        <Kpi label="Cellules géographiques" value={loading ? "…" : grid.length ? fmtNumber(grid.length) : "Indisponible"} />
      </div>
      <Note>Les comptes d'observations ne mesurent pas la taille des populations.</Note>

      <div className="grid-2">
        <Panel title="Observations par année">
          <Gate resource={analytics} unavailableTitle="Indicateurs OBIS batch indisponibles">
            {() =>
              byYear.length ? (
                <ChartFrame>
                  <ResponsiveContainer>
                    <BarChart data={byYear}>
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
        <Panel title="Espèces distinctes par année">
          <Gate resource={analytics} unavailableTitle="Indicateurs OBIS batch indisponibles">
            {() =>
              byYear.length ? (
                <ChartFrame>
                  <ResponsiveContainer>
                    <LineChart data={byYear}>
                      <CartesianGrid stroke={COLORS.grid} vertical={false} />
                      <XAxis dataKey="obs_year" tickLine={false} axisLine={false} />
                      <YAxis tickLine={false} axisLine={false} width={64} tickFormatter={(v) => fmtNumber(v)} />
                      <Tooltip {...tooltipStyle} formatter={(v) => fmtNumber(v)} />
                      <Line isAnimationActive={false} dataKey="species" name="Espèces" stroke={COLORS.coral} strokeWidth={2.5} dot={{ r: 4, fill: COLORS.coral }} />
                    </LineChart>
                  </ResponsiveContainer>
                </ChartFrame>
              ) : (
                <Empty>Indicateurs OBIS batch indisponibles.</Empty>
              )
            }
          </Gate>
        </Panel>
      </div>

      <Panel title="Espèces les plus observées" subtitle="Noms scientifiques tels que fournis par le traitement batch.">
        <Gate resource={analytics} unavailableTitle="Classement des espèces indisponible">
          {() =>
            top.length ? (
              <div className="grid-2">
                {cols && (
                  <ChartFrame height={Math.max(260, Math.min(top.length, 15) * 30)}>
                    <ResponsiveContainer>
                      <BarChart data={top.slice(0, 15)} layout="vertical" margin={{ left: 10 }}>
                        <CartesianGrid stroke={COLORS.grid} horizontal={false} />
                        <XAxis type="number" tickLine={false} axisLine={false} tickFormatter={(v) => fmtNumber(v)} />
                        <YAxis type="category" dataKey={cols.label} width={170} tickLine={false} axisLine={false} tick={{ fontSize: 12, fontStyle: "italic" }} />
                        <Tooltip {...tooltipStyle} formatter={(v) => fmtNumber(v)} />
                        <Bar isAnimationActive={false} dataKey={cols.value} name={cols.value} fill={COLORS.blue} radius={[0, 4, 4, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </ChartFrame>
                )}
                <DataTable rows={top} />
              </div>
            ) : (
              <Empty>Aucun classement d'espèces fourni par le batch.</Empty>
            )
          }
        </Gate>
      </Panel>

      <Panel title="Carte des observations" subtitle="Chaque cercle est une cellule de la grille spatiale ; sa taille suit le nombre d'observations.">
        <Gate resource={analytics} unavailableTitle="Grille spatiale indisponible">
          {() => <GulfMap grid={grid} height={480} />}
        </Gate>
      </Panel>
    </>
  );
}

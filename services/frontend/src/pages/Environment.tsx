import { Bar, BarChart, Brush, CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useData } from "../data";
import { fmtBytes, fmtNumber, fmtUnit, isNum, rowsOf, type Json } from "../api";
import { COLORS, ChartFrame, DataTable, Empty, Gate, Kpi, Note, Panel, tooltipStyle } from "../components/ui";

export default function Environment() {
  const { analytics, archive } = useData().data;
  const loading = analytics.status === "loading";
  const noaa: Json = analytics.status === "ok" ? analytics.data.data?.noaa ?? {} : {};
  const daily: Json[] = Array.isArray(noaa.daily) ? noaa.daily : [];
  const archives = rowsOf(archive, "archives");

  return (
    <>
      <div className="kpi-grid kpi-grid-4">
        <Kpi label="Lignes historiques" value={loading ? "…" : fmtNumber(noaa.historical_rows)} />
        <Kpi label="WTMP moyen" value={loading ? "…" : fmtUnit(noaa.mean_c, "°C")} />
        <Kpi label="WTMP minimum" value={loading ? "…" : fmtUnit(noaa.minimum_c, "°C")} />
        <Kpi label="WTMP maximum" value={loading ? "…" : fmtUnit(noaa.maximum_c, "°C")} />
      </div>

      <Panel title="Température de l'eau · moyenne journalière" subtitle="Bouée NDBC 42001. Faites glisser la bande du bas pour zoomer sur une période.">
        <Gate resource={analytics} unavailableTitle="Indicateurs NOAA batch indisponibles">
          {() =>
            daily.length ? (
              <ChartFrame height={380}>
                <ResponsiveContainer>
                  <LineChart data={daily}>
                    <CartesianGrid stroke={COLORS.grid} vertical={false} />
                    <XAxis dataKey="date" tickLine={false} axisLine={false} minTickGap={70} />
                    <YAxis tickLine={false} axisLine={false} width={48} domain={["auto", "auto"]} unit="°" />
                    <Tooltip {...tooltipStyle} formatter={(v) => `${fmtNumber(v, 2)} °C`} />
                    {isNum(noaa.mean_c) && <ReferenceLine y={noaa.mean_c} stroke={COLORS.coral} strokeDasharray="5 4" label={{ value: "moyenne", position: "insideTopRight", fill: COLORS.coral, fontSize: 12 }} />}
                    <Line isAnimationActive={false} dataKey="mean_wtmp_c" name="WTMP moyen" stroke={COLORS.navy} strokeWidth={1.5} dot={false} connectNulls={false} />
                    <Brush dataKey="date" height={26} stroke={COLORS.navy} travellerWidth={10} />
                  </LineChart>
                </ResponsiveContainer>
              </ChartFrame>
            ) : (
              <Empty>Série journalière NOAA indisponible.</Empty>
            )
          }
        </Gate>
        <Note>La source temps réel est un fichier NDBC roulant interrogé périodiquement, pas un capteur push.</Note>
      </Panel>

      <Panel title="Archives historiques NOAA" subtitle="Fichiers bruts de la station 42001 présents dans le stockage.">
        <Gate resource={archive} unavailableTitle="Liste des archives indisponible">
          {(value) =>
            archives.length ? (
              <div className="grid-2">
                <ChartFrame height={280}>
                  <ResponsiveContainer>
                    <BarChart data={archives}>
                      <CartesianGrid stroke={COLORS.grid} vertical={false} />
                      <XAxis dataKey="file" tickLine={false} axisLine={false} tick={{ fontSize: 11 }} tickFormatter={(v: string) => v.replace(/^42001h|\.txt\.gz$/g, "")} />
                      <YAxis tickLine={false} axisLine={false} width={70} tickFormatter={(v) => fmtBytes(v)} />
                      <Tooltip {...tooltipStyle} formatter={(v) => fmtBytes(v)} />
                      <Bar isAnimationActive={false} dataKey="bytes" name="Taille" fill={COLORS.teal} radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </ChartFrame>
                <div>
                  <DataTable rows={archives} searchable={false} />
                  <Note>Volume total : {fmtBytes(value.bytes_total)}</Note>
                </div>
              </div>
            ) : (
              <Empty>Aucune archive historique trouvée dans le stockage.</Empty>
            )
          }
        </Gate>
      </Panel>
    </>
  );
}

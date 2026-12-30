import { CircleMarker, MapContainer, TileLayer, Tooltip } from "react-leaflet";
import { fmtNumber, isNum, type Json } from "../api";
import { Empty } from "./ui";

/** Carte de la grille spatiale OBIS (lat, lon, observations) fournie par le batch. */
export default function GulfMap({ grid, height = 420 }: { grid: Json[]; height?: number }) {
  const points = grid.filter((cell) => isNum(cell.lat) && isNum(cell.lon));
  if (points.length === 0) return <Empty>Aucune cellule géographique fournie par le batch.</Empty>;
  const max = Math.max(...points.map((cell) => (isNum(cell.observations) ? cell.observations : 0)), 1);
  const bounds: [[number, number], [number, number]] = [
    [Math.min(...points.map((p) => p.lat)), Math.min(...points.map((p) => p.lon))],
    [Math.max(...points.map((p) => p.lat)), Math.max(...points.map((p) => p.lon))],
  ];
  return (
    <div className="map" style={{ height }}>
      <MapContainer bounds={bounds} boundsOptions={{ padding: [30, 30] }} scrollWheelZoom={false} style={{ height: "100%", width: "100%" }}>
        <TileLayer attribution='&copy; contributeurs <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
        {points.map((cell, index) => {
          const count = isNum(cell.observations) ? cell.observations : null;
          return (
            <CircleMarker
              key={index}
              center={[cell.lat, cell.lon]}
              radius={count === null ? 4 : 4 + 18 * Math.sqrt(count / max)}
              pathOptions={{ color: "#0b2a8f", weight: 1, fillColor: "#2f6fe4", fillOpacity: 0.45 }}
            >
              <Tooltip>
                <strong>{count === null ? "Observations indisponibles" : `${fmtNumber(count)} observations`}</strong>
                <br />
                {Math.abs(cell.lat).toFixed(2)}° {cell.lat < 0 ? "S" : "N"}, {Math.abs(cell.lon).toFixed(2)}° {cell.lon < 0 ? "O" : "E"}
              </Tooltip>
            </CircleMarker>
          );
        })}
      </MapContainer>
    </div>
  );
}

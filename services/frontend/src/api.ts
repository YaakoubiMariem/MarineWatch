// Accès aux endpoints FastAPI existants (services/api/app.py).
// Aucune donnée n'est inventée : une réponse absente ou en erreur reste "indisponible".

export type Json = Record<string, any>;

export type Resource<T = Json> =
  | { status: "loading" }
  | { status: "ok"; data: T }
  | { status: "unavailable"; detail: string };

export const ENDPOINTS = {
  summary: "/api/summary",
  analytics: "/api/dashboard/analytics",
  stream: "/api/noaa/stream-status",
  windows: "/api/noaa/window-metrics",
  anomalies: "/api/noaa/anomalies",
  historicalAnomalies: "/api/noaa/historical-anomalies",
  simulation: "/api/noaa/simulation",
  simWindows: "/api/noaa/simulation/windows",
  simAlerts: "/api/noaa/simulation/alerts",
  live: "/api/noaa/live",
  archive: "/api/noaa/archive",
} as const;

export type EndpointKey = keyof typeof ENDPOINTS;
export const REFRESH_MS = 10_000;
const TIMEOUT_MS = 8_000;

export async function fetchResource(path: string, honorAvailableFlag = true): Promise<Resource> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), TIMEOUT_MS);
  try {
    const response = await fetch(path, { signal: controller.signal, headers: { Accept: "application/json" } });
    if (!response.ok) {
      return { status: "unavailable", detail: `Erreur HTTP ${response.status} sur ${path}` };
    }
    const data = (await response.json()) as Json;
    if (data === null || typeof data !== "object") {
      return { status: "unavailable", detail: `Réponse inattendue sur ${path}` };
    }
    // Plusieurs endpoints signalent eux-mêmes l'indisponibilité (Cassandra, Kafka...).
    if (honorAvailableFlag && data.available === false) {
      return { status: "unavailable", detail: String(data.detail ?? "Données non disponibles pour le moment.") };
    }
    return { status: "ok", data };
  } catch (error) {
    const aborted = error instanceof DOMException && error.name === "AbortError";
    return {
      status: "unavailable",
      detail: aborted ? `Délai dépassé (${TIMEOUT_MS / 1000} s) sur ${path}` : `API injoignable sur ${path}`,
    };
  } finally {
    window.clearTimeout(timer);
  }
}

// ---------- Mise en forme (jamais de valeur de remplacement) ----------

export const NA = "Indisponible";

export function isNum(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

export function fmtNumber(value: unknown, digits = 0): string {
  if (!isNum(value)) return NA;
  return value.toLocaleString("fr-FR", { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

export function fmtUnit(value: unknown, unit: string, digits = 2): string {
  return isNum(value) ? `${fmtNumber(value, digits)} ${unit}` : NA;
}

export function fmtBytes(value: unknown): string {
  if (!isNum(value)) return NA;
  const units = ["o", "Ko", "Mo", "Go", "To"];
  let size = value;
  let index = 0;
  while (size >= 1024 && index < units.length - 1) {
    size /= 1024;
    index += 1;
  }
  return `${size.toLocaleString("fr-FR", { maximumFractionDigits: index === 0 ? 0 : 1 })} ${units[index]}`;
}

export function fmtDateTime(value: unknown): string {
  if (typeof value !== "string" || !value) return NA;
  const date = new Date(/[zZ]|[+-]\d\d:\d\d$/.test(value) ? value : value + "Z");
  if (Number.isNaN(date.getTime())) return value;
  return (
    date.toLocaleString("fr-FR", {
      timeZone: "UTC",
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    }) + " UTC"
  );
}

export function shortTime(value: unknown): string {
  if (typeof value !== "string" || !value) return "";
  const date = new Date(/[zZ]|[+-]\d\d:\d\d$/.test(value) ? value : value + "Z");
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString("fr-FR", { timeZone: "UTC", day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
}

/** Les fichiers NDBC codent les valeurs manquantes par "MM" : on renvoie null, jamais 0. */
export function ndbc(value: unknown): number | null {
  if (value === null || value === undefined || value === "" || value === "MM") return null;
  const parsed = typeof value === "number" ? value : Number.parseFloat(String(value));
  return Number.isFinite(parsed) ? parsed : null;
}

export function rowsOf(resource: Resource, key = "rows"): Json[] {
  if (resource.status !== "ok") return [];
  const rows = resource.data[key];
  return Array.isArray(rows) ? rows : [];
}

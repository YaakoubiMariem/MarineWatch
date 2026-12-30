import { useMemo, useState, type ReactNode } from "react";
import { AlertTriangle, ChevronDown, ChevronUp, Loader2, Search } from "lucide-react";
import { fmtNumber, isNum, type Json, type Resource } from "../api";

export const COLORS = {
  navy: "#0b2a8f",
  blue: "#2f6fe4",
  sky: "#58b7e8",
  teal: "#14a3a3",
  coral: "#f0603c",
  ink: "#0a1633",
  grid: "#e3e9f3",
  muted: "#6b7691",
};

export const tooltipStyle = {
  contentStyle: { borderRadius: 6, border: "1px solid #dbe3f0", boxShadow: "0 8px 24px rgba(10,22,51,.12)", fontSize: 13 },
  labelStyle: { fontWeight: 700, color: COLORS.ink },
};

export function Wave({ color = "currentColor", width = 96, className = "" }: { color?: string; width?: number; className?: string }) {
  return (
    <svg className={`wave ${className}`} width={width} height={12} viewBox="0 0 96 12" preserveAspectRatio="none" aria-hidden="true">
      <path d="M2 6c7.7-6 15.3-6 23 0s15.3 6 23 0 15.3-6 23 0 15.3 6 23 0" fill="none" stroke={color} strokeWidth="2.5" strokeLinecap="round" />
    </svg>
  );
}

export function Logo({ light = false }: { light?: boolean }) {
  const fg = light ? "#fff" : COLORS.navy;
  const bg = light ? COLORS.navy : "#fff";
  return (
    <span className="logo">
      <svg width="40" height="40" viewBox="0 0 40 40" aria-hidden="true">
        <circle cx="20" cy="20" r="18.5" fill={fg} stroke={fg} />
        <path d="M13 9c-3 5 3 7 0 11s3 6 0 11M20 7c-3 6 3 8 0 13s3 7 0 13M27 9c-3 5 3 7 0 11s3 6 0 11" fill="none" stroke={bg} strokeWidth="3" strokeLinecap="round" />
      </svg>
      <span className="logo-text" style={{ color: light ? "#fff" : COLORS.ink }}>
        MARINE
        <br />
        WATCH
      </span>
    </span>
  );
}

export function Kpi({ label, value, hint, icon, tone = "default" }: { label: string; value: ReactNode; hint?: ReactNode; icon?: ReactNode; tone?: "default" | "good" | "bad" | "sim" }) {
  const missing = value === "Indisponible" || value === null || value === undefined;
  return (
    <div className={`kpi kpi-${tone}`}>
      <div className="kpi-head">
        <span className="kpi-label">{label}</span>
        {icon && <span className="kpi-icon">{icon}</span>}
      </div>
      <div className={`kpi-value ${missing ? "kpi-missing" : ""}`}>{missing ? "Indisponible" : value}</div>
      {hint && <div className="kpi-hint">{hint}</div>}
    </div>
  );
}

export function Panel({ title, subtitle, children, aside, className = "" }: { title?: string; subtitle?: ReactNode; children: ReactNode; aside?: ReactNode; className?: string }) {
  return (
    <section className={`panel ${className}`}>
      {(title || aside) && (
        <header className="panel-head">
          <div>
            {title && <h2 className="panel-title">{title}</h2>}
            {title && <Wave color={COLORS.navy} width={64} />}
            {subtitle && <p className="panel-sub">{subtitle}</p>}
          </div>
          {aside && <div className="panel-aside">{aside}</div>}
        </header>
      )}
      {children}
    </section>
  );
}

export function Loading({ label = "Chargement des données…" }: { label?: string }) {
  return (
    <div className="state state-loading" role="status">
      <Loader2 className="spin" size={20} /> {label}
    </div>
  );
}

export function Unavailable({ title = "Données indisponibles", detail }: { title?: string; detail?: ReactNode }) {
  return (
    <div className="state state-unavailable" role="alert">
      <AlertTriangle size={20} />
      <div>
        <strong>{title}</strong>
        {detail && <p>{detail}</p>}
      </div>
    </div>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return <div className="state state-empty">{children}</div>;
}

/** Affiche le contenu seulement quand la ressource est réellement disponible. */
export function Gate({ resource, children, unavailableTitle }: { resource: Resource; children: (data: Json) => ReactNode; unavailableTitle?: string }) {
  if (resource.status === "loading") return <Loading />;
  if (resource.status === "unavailable") return <Unavailable title={unavailableTitle} detail={resource.detail} />;
  return <>{children(resource.data)}</>;
}

export function Badge({ tone, children }: { tone: "good" | "bad" | "neutral" | "sim" | "warn"; children: ReactNode }) {
  return <span className={`badge badge-${tone}`}>{children}</span>;
}

export function Note({ children }: { children: ReactNode }) {
  return <p className="note">{children}</p>;
}

function flatten(row: Json): Json {
  const out: Json = {};
  for (const [key, value] of Object.entries(row)) {
    if (value && typeof value === "object" && !Array.isArray(value)) {
      for (const [sub, subValue] of Object.entries(value as Json)) {
        out[`${key}.${sub}`] = subValue !== null && typeof subValue === "object" ? JSON.stringify(subValue) : subValue;
      }
    } else if (Array.isArray(value)) {
      out[key] = JSON.stringify(value);
    } else {
      out[key] = value;
    }
  }
  return out;
}

function cell(value: unknown): string {
  if (value === null || value === undefined || value === "") return "—";
  if (isNum(value)) return Number.isInteger(value) ? fmtNumber(value) : value.toLocaleString("fr-FR", { maximumFractionDigits: 4 });
  if (typeof value === "boolean") return value ? "oui" : "non";
  return String(value);
}

export function DataTable({ rows, pageSize = 10, searchable = true, emptyLabel = "Aucune ligne à afficher." }: { rows: Json[]; pageSize?: number; searchable?: boolean; emptyLabel?: string }) {
  const [sort, setSort] = useState<{ key: string; dir: 1 | -1 } | null>(null);
  const [page, setPage] = useState(0);
  const [query, setQuery] = useState("");

  const flat = useMemo(() => rows.map(flatten), [rows]);
  const columns = useMemo(() => {
    const seen: string[] = [];
    for (const row of flat) for (const key of Object.keys(row)) if (!seen.includes(key)) seen.push(key);
    return seen;
  }, [flat]);

  const visible = useMemo(() => {
    const needle = query.trim().toLowerCase();
    let result = needle ? flat.filter((row) => columns.some((key) => String(row[key] ?? "").toLowerCase().includes(needle))) : flat;
    if (sort) {
      result = [...result].sort((a, b) => {
        const x = a[sort.key];
        const y = b[sort.key];
        if (x === y) return 0;
        if (x === null || x === undefined) return 1;
        if (y === null || y === undefined) return -1;
        const nx = Number(x);
        const ny = Number(y);
        if (Number.isFinite(nx) && Number.isFinite(ny)) return (nx - ny) * sort.dir;
        return String(x).localeCompare(String(y), "fr") * sort.dir;
      });
    }
    return result;
  }, [flat, columns, query, sort]);

  if (rows.length === 0) return <Empty>{emptyLabel}</Empty>;

  const pages = Math.max(1, Math.ceil(visible.length / pageSize));
  const current = Math.min(page, pages - 1);
  const slice = visible.slice(current * pageSize, current * pageSize + pageSize);

  return (
    <div className="table-wrap">
      {searchable && rows.length > 5 && (
        <label className="table-search">
          <Search size={15} />
          <input value={query} onChange={(event) => { setQuery(event.target.value); setPage(0); }} placeholder="Filtrer le tableau…" aria-label="Filtrer le tableau" />
        </label>
      )}
      <div className="table-scroll">
        <table className="table">
          <thead>
            <tr>
              {columns.map((key) => (
                <th key={key}>
                  <button type="button" onClick={() => setSort((prev) => (prev?.key === key ? (prev.dir === 1 ? { key, dir: -1 } : null) : { key, dir: 1 }))}>
                    {key}
                    {sort?.key === key ? (sort.dir === 1 ? <ChevronUp size={13} /> : <ChevronDown size={13} />) : null}
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {slice.map((row, index) => (
              <tr key={index}>
                {columns.map((key) => (
                  <td key={key} className={isNum(row[key]) ? "num" : ""}>{cell(row[key])}</td>
                ))}
              </tr>
            ))}
            {slice.length === 0 && (
              <tr><td colSpan={columns.length} className="table-none">Aucun résultat pour ce filtre.</td></tr>
            )}
          </tbody>
        </table>
      </div>
      <div className="table-foot">
        <span>{fmtNumber(visible.length)} ligne{visible.length > 1 ? "s" : ""}</span>
        {pages > 1 && (
          <span className="pager">
            <button type="button" disabled={current === 0} onClick={() => setPage(current - 1)}>Précédent</button>
            <span>{current + 1} / {pages}</span>
            <button type="button" disabled={current >= pages - 1} onClick={() => setPage(current + 1)}>Suivant</button>
          </span>
        )}
      </div>
    </div>
  );
}

/** Affichage générique d'un objet JSON (rapport qualité, statuts...) sans rien inventer. */
export function KeyValue({ data }: { data: Json }) {
  const entries = Object.entries(data);
  if (entries.length === 0) return <Empty>Aucune information fournie par l'API.</Empty>;
  return (
    <dl className="kv">
      {entries.map(([key, value]) => (
        <div className="kv-row" key={key}>
          <dt>{key}</dt>
          <dd>
            {Array.isArray(value) ? (
              value.length > 0 && value.every((item) => item && typeof item === "object") ? (
                <DataTable rows={value as Json[]} pageSize={8} searchable={false} />
              ) : (
                cell(value.join(", "))
              )
            ) : value && typeof value === "object" ? (
              <KeyValue data={value as Json} />
            ) : (
              cell(value)
            )}
          </dd>
        </div>
      ))}
    </dl>
  );
}

export function ChartFrame({ height = 300, children }: { height?: number; children: ReactNode }) {
  return <div className="chart" style={{ height }}>{children}</div>;
}

import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation, Link } from "react-router-dom";
import { Activity, AlertTriangle, BarChart3, FlaskConical, Fish, LayoutDashboard, Menu, Pause, Play, RefreshCw, ShieldCheck, Thermometer, X } from "lucide-react";
import { DataProvider, useData } from "../data";
import { REFRESH_MS } from "../api";
import { Logo, Unavailable } from "./ui";

const NAV = [
  { to: "/dashboard", label: "Vue générale", icon: LayoutDashboard, end: true },
  { to: "/dashboard/biodiversite", label: "Biodiversité OBIS", icon: Fish },
  { to: "/dashboard/environnement", label: "Environnement NOAA", icon: Thermometer },
  { to: "/dashboard/streaming", label: "Streaming Kafka", icon: Activity },
  { to: "/dashboard/anomalies", label: "Anomalies WTMP", icon: AlertTriangle },
  { to: "/dashboard/fenetres", label: "Fenêtres statistiques", icon: BarChart3 },
  { to: "/dashboard/qualite", label: "Qualité des données", icon: ShieldCheck },
];

function Shell() {
  const { data, lastUpdated, refreshing, paused, setPaused, refresh } = useData();
  const [open, setOpen] = useState(false);
  const location = useLocation();
  useEffect(() => setOpen(false), [location.pathname]);

  const title = [...NAV, { to: "/dashboard/simulation", label: "Bac à sable simulé" }].find((item) => item.to === location.pathname)?.label ?? "Dashboard";
  const summary = data.summary;
  const acquisitionMissing =
    summary.status === "unavailable" || (summary.status === "ok" && !(summary.data.acquisition && Object.keys(summary.data.acquisition).length));

  return (
    <div className="dash">
      <aside className={`sidebar ${open ? "is-open" : ""}`}>
        <div className="sidebar-top">
          <Link to="/" aria-label="Retour à l'accueil MarineWatch"><Logo light /></Link>
          <button className="icon-btn sidebar-close" type="button" onClick={() => setOpen(false)} aria-label="Fermer le menu"><X size={20} /></button>
        </div>
        <p className="sidebar-caption">Golfe du Mexique · OBIS 2000–2004 · NDBC 42001</p>
        <nav className="sidebar-nav" aria-label="Sections du dashboard">
          <span className="sidebar-group">Données réelles</span>
          {NAV.map(({ to, label, icon: Icon, end }) => (
            <NavLink key={to} to={to} end={end} className={({ isActive }) => `sidebar-link ${isActive ? "is-active" : ""}`}>
              <Icon size={18} /> {label}
            </NavLink>
          ))}
          <span className="sidebar-group sidebar-group-sim">Données simulées</span>
          <NavLink to="/dashboard/simulation" className={({ isActive }) => `sidebar-link sidebar-link-sim ${isActive ? "is-active" : ""}`}>
            <FlaskConical size={18} /> Bac à sable simulé
          </NavLink>
        </nav>
        <div className="sidebar-foot">
          <span className={`pulse ${paused ? "is-paused" : ""}`} />
          {paused ? "Actualisation en pause" : `Actualisation toutes les ${REFRESH_MS / 1000} s`}
        </div>
      </aside>
      {open && <button className="scrim" type="button" aria-label="Fermer le menu" onClick={() => setOpen(false)} />}

      <div className="dash-main">
        <header className="topbar">
          <button className="icon-btn topbar-menu" type="button" onClick={() => setOpen(true)} aria-label="Ouvrir le menu"><Menu size={22} /></button>
          <div className="topbar-title">
            <h1>{title}</h1>
          </div>
          <div className="topbar-actions">
            <span className="topbar-time">
              {lastUpdated ? `Mis à jour à ${lastUpdated.toLocaleTimeString("fr-FR")}` : "Première lecture en cours…"}
            </span>
            <button className="btn btn-ghost" type="button" onClick={() => setPaused(!paused)}>
              {paused ? <Play size={15} /> : <Pause size={15} />} {paused ? "Reprendre" : "Pause"}
            </button>
            <button className="btn btn-primary" type="button" onClick={refresh} disabled={refreshing}>
              <RefreshCw size={15} className={refreshing ? "spin" : ""} /> Actualiser
            </button>
          </div>
        </header>
        <main className="dash-content">
          {acquisitionMissing && (
            <Unavailable
              title="L'API d'acquisition est indisponible."
              detail={<>Aucun indicateur de remplacement n'est affiché. {summary.status === "unavailable" ? summary.detail : "Le rapport d'acquisition est vide."}</>}
            />
          )}
          <Outlet />
        </main>
      </div>
    </div>
  );
}

export default function DashboardLayout() {
  return (
    <DataProvider>
      <Shell />
    </DataProvider>
  );
}

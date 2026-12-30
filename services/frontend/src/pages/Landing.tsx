import { Link } from "react-router-dom";
import { Activity, AlertTriangle, ArrowRight, BarChart3, Fish, ShieldCheck, Thermometer } from "lucide-react";
import { COLORS, Logo, Wave } from "../components/ui";

const MODULES = [
  { to: "/dashboard/biodiversite", icon: Fish, title: "Biodiversité OBIS", text: "Espèces observées, noms scientifiques, positions et dates d'observation." },
  { to: "/dashboard/environnement", icon: Thermometer, title: "Environnement NOAA", text: "Température de l'eau, vent, pression atmosphérique et autres mesures océaniques." },
  { to: "/dashboard/streaming", icon: Activity, title: "Streaming Kafka", text: "Les derniers relevés de la bouée, reçus au fil de l'eau." },
  { to: "/dashboard/anomalies", icon: AlertTriangle, title: "Anomalies WTMP", text: "Détection automatique des écarts de température de l'eau." },
  { to: "/dashboard/fenetres", icon: BarChart3, title: "Fenêtres statistiques", text: "Moyenne, minimum et maximum par fenêtre de temps." },
  { to: "/dashboard/qualite", icon: ShieldCheck, title: "Qualité des données", text: "Contrôles sur les données collectées et traitées." },
];

export default function Landing() {
  return (
    <div className="landing">
      <header className="lnav">
        <div className="lnav-inner">
          <Link to="/" aria-label="MarineWatch, accueil"><Logo /></Link>
          <nav className="lnav-links" aria-label="Navigation principale">
            <a href="#mission">Notre mission</a>
            <a href="#donnees">Données</a>
            <a href="#analyses">Analyses</a>
            <a href="#zone">Zone d'étude</a>
          </nav>
          <span className="lnav-sep" />
          <Link className="lnav-live" to="/dashboard/streaming">Temps réel</Link>
          <Link className="btn btn-primary btn-pill lnav-cta" to="/dashboard">Dashboard</Link>
        </div>
      </header>

      <section className="hero">
        <div className="hero-inner">
          <h1>
            Surveiller
            <br />
            l'océan
          </h1>
          <Wave color="#fff" width={200} className="hero-wave" />
          <p className="hero-sub">Golfe du Mexique · 2000–2004</p>
          <Link className="btn btn-outline-light btn-pill" to="/dashboard">Ouvrir le dashboard</Link>
        </div>
      </section>

      <div className="lbody">
        <aside className="lfacts" id="zone">
          <Wave color={COLORS.navy} width={90} />
          <h2>Zone d'étude</h2>
          <dl>
            <div><dt>Région</dt><dd>Golfe du Mexique</dd></div>
            <div><dt>Période</dt><dd>2000 – 2004</dd></div>
            <div><dt>Bouée NOAA</dt><dd>n° 42001</dd></div>
          </dl>
          <p>Une bouée océanographique NOAA et des observations d'espèces marines, réunies sur une même période pour être comparées.</p>
        </aside>

        <div className="lcard">
          <div className="lcard-grid">
            <div id="mission">
              <Wave color={COLORS.navy} width={90} />
              <h2>Comprendre la mer par ses données, biologiques et environnementales</h2>
              <p>
                MarineWatch est une plateforme Big Data de surveillance et d'analyse de l'environnement marin. Elle collecte, stocke et analyse
                les données pour produire des statistiques et suivre leur évolution.
              </p>
              <Link className="btn btn-primary btn-pill btn-sm" to="/dashboard">Voir les indicateurs <ArrowRight size={16} /></Link>
              <svg className="deco" width="170" height="44" viewBox="0 0 170 44" aria-hidden="true">
                <path d="M4 30c8-8 16-8 24 0s16 8 24 0 16-8 24 0 16 8 24 0" fill="none" stroke={COLORS.coral} strokeWidth="2.5" strokeDasharray="1 7" strokeLinecap="round" />
                <g fill="none" stroke={COLORS.coral} strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M128 30c0-9 6-14 14-14s14 5 14 14" />
                  <path d="M124 34h36M130 34l-4 7M142 34v7M154 34l4 7M136 16l-5-9M148 16l5-9" />
                </g>
              </svg>
            </div>
            <div className="collage">
              <img className="collage-a" src="/images/dolphin.jpg" alt="Dauphin nageant sous la surface" loading="lazy" />
              <img className="collage-b" src="/images/buoy.jpg" alt="Bouée océanographique en pleine mer" loading="lazy" />
            </div>

            <div id="donnees" className="ltypes">
              <article>
                <h3>Données biologiques</h3>
                <p>Les observations d'espèces marines, leurs noms scientifiques, leurs positions géographiques et leurs dates d'observation.</p>
              </article>
              <article>
                <h3>Données environnementales</h3>
                <p>La température de l'eau, la vitesse du vent, la pression atmosphérique et d'autres mesures océaniques.</p>
              </article>
              <article className="ltypes-note">
                <h3>Le saviez-vous ?</h3>
                <p>La plateforme détecte automatiquement certaines anomalies environnementales à partir des mesures reçues.</p>
                <Link className="btn btn-primary btn-pill btn-sm" to="/dashboard/anomalies">Voir les anomalies <ArrowRight size={16} /></Link>
              </article>
            </div>

            <div id="analyses" className="lmods">
              <h2>Dans le dashboard</h2>
              <Wave color={COLORS.navy} width={90} />
              <ul>
                {MODULES.map(({ to, icon: Icon, title, text }) => (
                  <li key={to}>
                    <Link to={to}>
                      <span className="lmods-icon"><Icon size={13} /></span>
                      <span>
                        <strong>{title}</strong>
                        <small>{text}</small>
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </div>

      <footer className="lfoot">
        <Logo light />
        <p>MarineWatch · Plateforme Big Data de surveillance de l'environnement marin · Golfe du Mexique, 2000–2004 · Bouée NOAA 42001</p>
        <Link className="btn btn-outline-light btn-pill btn-sm" to="/dashboard">Ouvrir le dashboard</Link>
      </footer>
    </div>
  );
}

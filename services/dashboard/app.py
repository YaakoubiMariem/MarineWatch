"""MarineWatch dashboard; batch and live metrics come from API/Cassandra."""
import os

import pandas as pd
import requests
import streamlit as st

API = os.getenv("MARINEWATCH_API_URL", "http://localhost:18001").rstrip("/")
st.set_page_config(page_title="MarineWatch | Golfe du Mexique", page_icon="🌊", layout="wide")


def get(path: str) -> dict:
    try:
        response = requests.get(API + path, timeout=8)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as exc:
        return {"available": False, "detail": str(exc)}


def display_number(value, digits=0):
    if value is None:
        return "Indisponible"
    return f"{value:,.{digits}f}".replace(",", " ")


@st.fragment(run_every=10)
def render_dashboard():
    summary = get("/api/summary")
    analytics = get("/api/dashboard/analytics")
    stream = get("/api/noaa/stream-status")
    windows = get("/api/noaa/window-metrics")
    anomalies = get("/api/noaa/anomalies")
    simulation = get("/api/noaa/simulation")
    simulation_windows = get("/api/noaa/simulation/windows")
    simulation_alerts = get("/api/noaa/simulation/alerts")
    st.title("MarineWatch")
    st.caption("Golfe du Mexique · OBIS 2000–2004 · NDBC 42001 · Lakehouse + Lambda · actualisation toutes les 10 s")
    if not summary.get("acquisition"):
        st.error("L’API d’acquisition est indisponible. Aucun indicateur de remplacement n’est affiché.")
        return

    batch = analytics.get("data", {}) if analytics.get("available") else {}
    obis = batch.get("obis", {})
    noaa = batch.get("noaa", {})
    quality = batch.get("quality", {})
    live_rows = (stream.get("latest_observation") or {}).get("payload")
    anomaly_rows = anomalies.get("rows", []) if anomalies.get("available") else []
    metric_rows = windows.get("rows", []) if windows.get("available") else []

    st.header("Vue générale")
    if not analytics.get("available"):
        st.warning("Les indicateurs batch ne sont pas encore servis par Cassandra. Exécutez le job batch après validation du déploiement.")
    cards = st.columns(5)
    cards[0].metric("Observations OBIS Silver", display_number(obis.get("observations")))
    cards[1].metric("Espèces distinctes", display_number(obis.get("distinct_species")))
    cards[2].metric("Mesures NOAA historiques", display_number(noaa.get("historical_rows")))
    cards[3].metric("Alertes statistiques", display_number(len(anomaly_rows)))
    cards[4].metric("Kafka réel", "Connecté" if stream.get("kafka", {}).get("connected") else "Indisponible")
    if analytics.get("updated_at"):
        st.caption("Dernière écriture Cassandra batch : " + analytics["updated_at"])
    st.caption("Les comptes d’observations ne mesurent pas la taille des populations; une alerte ne prouve pas une anomalie écologique.")

    st.header("Biodiversité · OBIS")
    left, right = st.columns(2)
    if obis.get("by_year"):
        years = pd.DataFrame(obis["by_year"]).set_index("obs_year")
        left.bar_chart(years["observations"])
        right.line_chart(years["species"])
    else:
        st.info("Indicateurs OBIS batch indisponibles.")
    if obis.get("top_species"):
        st.dataframe(pd.DataFrame(obis["top_species"]), use_container_width=True, hide_index=True)
    if obis.get("spatial_grid"):
        st.map(pd.DataFrame(obis["spatial_grid"]).rename(columns={"lat": "latitude", "lon": "longitude"}),
               latitude="latitude", longitude="longitude", size="observations")
    if quality:
        st.subheader("Qualité des données batch")
        st.json(quality)

    st.header("Environnement marin · NDBC 42001 réel")
    if noaa:
        metrics = st.columns(4)
        metrics[0].metric("Lignes historiques", display_number(noaa.get("historical_rows")))
        metrics[1].metric("WTMP moyen", display_number(noaa.get("mean_c"), 2) + " °C")
        metrics[2].metric("WTMP minimum", display_number(noaa.get("minimum_c"), 2) + " °C")
        metrics[3].metric("WTMP maximum", display_number(noaa.get("maximum_c"), 2) + " °C")
        if noaa.get("daily"):
            st.line_chart(pd.DataFrame(noaa["daily"]).set_index("date")[["mean_wtmp_c"]])
    st.caption("La source temps réel est un fichier NDBC roulant interrogé périodiquement, pas un capteur push.")

    st.header("Streaming réel")
    producer = stream.get("producer", {})
    consumer = stream.get("consumer", {})
    live = st.columns(4)
    live[0].metric("Dernière observation", (live_rows or {}).get("timestamp", "Indisponible"))
    live[1].metric("Dernier relevé reçu", consumer.get("last_observed_at", "Indisponible"))
    live[2].metric("Messages Cassandra", display_number(stream.get("messages_committed")))
    live[3].metric("État producteur", "OK" if producer.get("last_successful_poll_at") else "Inconnu")
    if live_rows:
        st.dataframe([live_rows], use_container_width=True, hide_index=True)
    if metric_rows:
        st.dataframe(pd.DataFrame(metric_rows), use_container_width=True, hide_index=True)
    if anomaly_rows:
        st.dataframe(pd.DataFrame(anomaly_rows), use_container_width=True, hide_index=True)

    st.header("Bac à sable simulé · isolé des observations réelles")
    st.caption("Topic Kafka noaa-42001-simulated → keyspace Cassandra marinewatch_simulation. Ces événements ne sont pas des observations NDBC.")
    sim_rows = simulation.get("rows", []) if simulation.get("available") else []
    if sim_rows:
        st.dataframe([{**row, "payload": row.get("payload")} for row in sim_rows], use_container_width=True, hide_index=True)
    else:
        st.info("Aucun événement simulé servi; activez le profil Compose simulation après validation du déploiement.")
    if simulation_windows.get("rows"):
        st.subheader("Fenêtres de 30 secondes calculées par Spark Structured Streaming")
        st.dataframe(pd.DataFrame(simulation_windows["rows"]), use_container_width=True, hide_index=True)
    if simulation_alerts.get("rows"):
        st.subheader("Alertes simulées (isolées)")
        st.dataframe(pd.DataFrame(simulation_alerts["rows"]), use_container_width=True, hide_index=True)


render_dashboard()

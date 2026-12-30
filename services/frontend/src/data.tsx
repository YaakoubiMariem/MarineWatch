import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { ENDPOINTS, REFRESH_MS, fetchResource, type EndpointKey, type Resource } from "./api";

type DataState = Record<EndpointKey, Resource>;

type DataContextValue = {
  data: DataState;
  lastUpdated: Date | null;
  refreshing: boolean;
  paused: boolean;
  setPaused: (paused: boolean) => void;
  refresh: () => void;
};

const keys = Object.keys(ENDPOINTS) as EndpointKey[];
const initial = Object.fromEntries(keys.map((key) => [key, { status: "loading" }])) as DataState;
const DataContext = createContext<DataContextValue | null>(null);

export function DataProvider({ children }: { children: ReactNode }) {
  const [data, setData] = useState<DataState>(initial);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [paused, setPaused] = useState(false);
  const running = useRef(false);
  const alive = useRef(true);

  const refresh = useCallback(async () => {
    if (running.current) return; // jamais deux rafraîchissements en parallèle
    running.current = true;
    setRefreshing(true);
    const results = await Promise.all(// "stream-status" regroupe Kafka + producteur + consommateur : on garde le détail
      // même si l'ensemble n'est pas "available", chaque page vérifie ensuite chaque champ.
      keys.map((key) => fetchResource(ENDPOINTS[key], key !== "stream")));
    running.current = false;
    if (!alive.current) return;
    setData(Object.fromEntries(keys.map((key, index) => [key, results[index]])) as DataState);
    setLastUpdated(new Date());
    setRefreshing(false);
  }, []);

  useEffect(() => {
    alive.current = true;
    void refresh();
    return () => {
      alive.current = false;
    };
  }, [refresh]);

  // Rafraîchissement automatique toutes les 10 secondes.
  useEffect(() => {
    if (paused) return;
    const timer = window.setInterval(() => void refresh(), REFRESH_MS);
    return () => window.clearInterval(timer);
  }, [paused, refresh]);

  return (
    <DataContext.Provider value={{ data, lastUpdated, refreshing, paused, setPaused, refresh: () => void refresh() }}>
      {children}
    </DataContext.Provider>
  );
}

export function useData(): DataContextValue {
  const value = useContext(DataContext);
  if (!value) throw new Error("useData doit être utilisé dans DataProvider");
  return value;
}

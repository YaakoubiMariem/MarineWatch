import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// En développement, /api est redirigé vers FastAPI (port hôte 18001 par défaut,
// comme l'ancien dashboard Streamlit). En production, c'est Nginx qui s'en charge.
const apiTarget = process.env.MARINEWATCH_API_URL || "http://localhost:18001";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "0.0.0.0",
    port: 5173,
    proxy: { "/api": { target: apiTarget, changeOrigin: true } },
  },
  preview: {
    host: "0.0.0.0",
    port: 4173,
    proxy: { "/api": { target: apiTarget, changeOrigin: true } },
  },
});

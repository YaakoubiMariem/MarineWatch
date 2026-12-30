import { Navigate, Route, Routes } from "react-router-dom";
import Landing from "./pages/Landing";
import DashboardLayout from "./components/DashboardLayout";
import Overview from "./pages/Overview";
import Biodiversity from "./pages/Biodiversity";
import Environment from "./pages/Environment";
import Streaming from "./pages/Streaming";
import Anomalies from "./pages/Anomalies";
import Windows from "./pages/Windows";
import Simulation from "./pages/Simulation";
import Quality from "./pages/Quality";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/dashboard" element={<DashboardLayout />}>
        <Route index element={<Overview />} />
        <Route path="biodiversite" element={<Biodiversity />} />
        <Route path="environnement" element={<Environment />} />
        <Route path="streaming" element={<Streaming />} />
        <Route path="anomalies" element={<Anomalies />} />
        <Route path="fenetres" element={<Windows />} />
        <Route path="simulation" element={<Simulation />} />
        <Route path="qualite" element={<Quality />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

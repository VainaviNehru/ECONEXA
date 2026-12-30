import { useState } from "react";
import Sidebar from "./components/Sidebar";
import DataModulePage from "./pages/DataModulePage";
import HistoricalPlfsPage from "./pages/HistoricalPlfsPage";
import Overview from "./pages/Overview";
import StatisticalAnalysisPage from "./pages/StatisticalAnalysisPage";

export default function App() {
  const [active, setActive] = useState("Overview");

  return (
    <div className="app-shell">
      <Sidebar active={active} onChange={setActive} />
      <main className="main-content">
        {active === "Overview" ? (
          <Overview />
        ) : active === "Statistical Analysis" ? (
          <StatisticalAnalysisPage />
        ) : active === "Historical PLFS" ? (
          <HistoricalPlfsPage />
        ) : (
          <DataModulePage active={active} />
        )}
      </main>
    </div>
  );
}

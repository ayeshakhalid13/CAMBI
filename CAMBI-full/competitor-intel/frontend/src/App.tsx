import { Routes, Route } from 'react-router-dom';
import Layout from './components/layout/Layout';
import DashboardPage from './components/dashboard/DashboardPage';
import CompetitorListPage from './components/competitors/CompetitorListPage';
import CompetitorDetailPage from './components/competitors/CompetitorDetailPage';
import ReportListPage from './components/reports/ReportListPage';
import ReportDetailPage from './components/reports/ReportDetailPage';

function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/competitors" element={<CompetitorListPage />} />
        <Route path="/competitors/:id" element={<CompetitorDetailPage />} />
        <Route path="/reports" element={<ReportListPage />} />
        <Route path="/reports/:id" element={<ReportDetailPage />} />
        <Route path="/settings" element={<div className="p-8"><h1 className="text-2xl font-bold">Settings</h1><p className="text-dark-400 mt-2">Account settings and preferences coming soon.</p></div>} />
      </Route>
    </Routes>
  );
}

export default App;

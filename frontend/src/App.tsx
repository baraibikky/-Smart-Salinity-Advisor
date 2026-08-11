// src/App.tsx
import { Routes, Route } from 'react-router-dom'
import Layout from './components/layout/Layout'
import Dashboard from './pages/Dashboard'
import AlertCenter from './pages/AlertCenter'
import CropAdvisor from './pages/CropAdvisor'
import ReclamationPlan from './pages/ReclamationPlan'
import Settings from './pages/Settings'

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/"              element={<Dashboard />} />
        <Route path="/alerts"        element={<AlertCenter />} />
        <Route path="/crops"         element={<CropAdvisor />} />
        <Route path="/reclamation"   element={<ReclamationPlan />} />
        <Route path="/settings"      element={<Settings />} />
      </Routes>
    </Layout>
  )
}

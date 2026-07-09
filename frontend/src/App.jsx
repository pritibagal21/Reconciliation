import { Routes, Route } from 'react-router-dom'
import Sidebar from './components/Sidebar.jsx'
import Dashboard from './pages/Dashboard.jsx'
import Upload from './pages/Upload.jsx'
import History from './pages/History.jsx'
import ComparisonDetails from './pages/ComparisonDetails.jsx'
import DatasetDetail from './pages/DatasetDetail.jsx'
import Assistant from './pages/Assistant.jsx'

export default function App() {
  return (
    <div className="flex min-h-screen bg-bg">
      <Sidebar />
      <main className="flex-1 px-8 py-8 max-w-6xl">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/upload" element={<Upload />} />
          <Route path="/history" element={<History />} />
          <Route path="/dataset/:datasetId" element={<DatasetDetail />} />
          <Route path="/comparisons/:comparisonId" element={<ComparisonDetails />} />
          <Route path="/assistant" element={<Assistant />} />
        </Routes>
      </main>
    </div>
  )
}

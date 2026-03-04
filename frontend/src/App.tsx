import { BrowserRouter as Router, Routes, Route, NavLink } from 'react-router-dom';
import { Home, Play, Calendar, Plug, FileCode, UserCircle } from 'lucide-react';
import IntegrationsList from './pages/IntegrationsList';
import CreateIntegration from './pages/CreateIntegration';
import ConfigureWorkflow from './pages/ConfigureWorkflow';
import ScheduleManager from './pages/ScheduleManager';
import ConnectorManager from './pages/ConnectorManager';
import ExecutionMonitor from './pages/ExecutionMonitor';

const navItems = [
  { to: '/', label: 'Integrations', icon: Home, end: true },
  { to: '/executions', label: 'Executions', icon: Play },
  { to: '/schedules', label: 'Schedules', icon: Calendar },
  { to: '/connectors', label: 'Connectors', icon: Plug },
];

function App() {
  return (
    <Router>
      <div className="flex flex-col h-screen bg-gray-50">
        {/* Top Header */}
        <header className="h-14 bg-white border-b flex items-center px-6 flex-shrink-0 z-10">
          <div className="flex items-center gap-2">
            <FileCode className="h-6 w-6 text-blue-600" />
            <span className="text-base font-bold text-gray-900">AI Integration Platform</span>
          </div>
          <div className="ml-auto flex items-center gap-3">
            <button className="flex items-center gap-2 text-sm text-gray-600 hover:text-gray-900 transition-colors">
              <UserCircle className="h-8 w-8 text-gray-400 hover:text-blue-600 transition-colors" />
            </button>
          </div>
        </header>

        {/* Body: sidebar + content */}
        <div className="flex flex-1 overflow-hidden">
        {/* Left Sidebar */}
        <aside className="w-56 bg-white border-r flex-shrink-0 flex flex-col">
          {/* Navigation */}
          <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
            {navItems.map(({ to, label, icon: Icon, end }) => (
              <NavLink
                key={to}
                to={to}
                end={end}
                className={({ isActive }) =>
                  `flex items-center px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-blue-50 text-blue-700'
                      : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
                  }`
                }
              >
                <Icon className="h-4 w-4 mr-3 flex-shrink-0" />
                {label}
              </NavLink>
            ))}
          </nav>

          {/* Sidebar footer */}
          <div className="px-4 py-3 border-t">
            <p className="text-xs text-gray-400">Powered by Claude &amp; Oracle 23c</p>
          </div>
        </aside>

        {/* Main Content */}
        <div className="flex-1 flex flex-col overflow-hidden">
          <main className="flex-1 overflow-y-auto p-8">
            <Routes>
              <Route path="/" element={<IntegrationsList />} />
              <Route path="/integrations/create" element={<CreateIntegration />} />
              <Route path="/integrations/:id/configure" element={<ConfigureWorkflow />} />
              <Route path="/executions" element={<ExecutionMonitor />} />
              <Route path="/schedules" element={<ScheduleManager />} />
              <Route path="/connectors" element={<ConnectorManager />} />
            </Routes>
          </main>
        </div>
        </div>
      </div>
    </Router>
  );
}

export default App;

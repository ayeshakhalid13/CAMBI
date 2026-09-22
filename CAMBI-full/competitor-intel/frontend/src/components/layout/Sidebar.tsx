import { NavLink } from 'react-router-dom';

const navItems = [
  { to: '/', label: 'Dashboard', icon: '📊' },
  { to: '/competitors', label: 'Competitors', icon: '🏢' },
  { to: '/reports', label: 'Reports', icon: '📋' },
  { to: '/settings', label: 'Settings', icon: '⚙️' },
];

export default function Sidebar() {
  return (
    <aside className="w-64 bg-dark-900 border-r border-dark-700 flex flex-col">
      <div className="p-6 border-b border-dark-700">
        <h1 className="text-xl font-bold text-white flex items-center gap-2">
          <span className="text-primary-400">🔍</span>
          Competitor Intel
        </h1>
        <p className="text-xs text-dark-400 mt-1">Intelligence Dashboard</p>
      </div>

      <nav className="flex-1 p-4 space-y-1">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === '/'}
            className={({ isActive }) =>
              `flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-primary-600/20 text-primary-400'
                  : 'text-dark-300 hover:bg-dark-800 hover:text-white'
              }`
            }
          >
            <span className="text-lg">{item.icon}</span>
            {item.label}
          </NavLink>
        ))}
      </nav>

      <div className="p-4 border-t border-dark-700">
        <div className="bg-dark-800 rounded-lg p-4">
          <p className="text-xs text-dark-400">Plan</p>
          <p className="text-sm font-medium text-white mt-1">Professional</p>
          <div className="mt-2 w-full bg-dark-700 rounded-full h-2">
            <div className="bg-primary-500 h-2 rounded-full" style={{ width: '65%' }} />
          </div>
          <p className="text-xs text-dark-400 mt-1">65 of 100 competitors used</p>
        </div>
      </div>
    </aside>
  );
}

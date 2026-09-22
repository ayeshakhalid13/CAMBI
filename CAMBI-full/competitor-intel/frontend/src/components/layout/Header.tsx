import { useState } from 'react';

export default function Header() {
  const [showNotifications, setShowNotifications] = useState(false);

  return (
    <header className="h-16 bg-dark-900 border-b border-dark-700 flex items-center justify-between px-6">
      <div className="flex items-center gap-4">
        <div className="relative">
          <input
            type="text"
            placeholder="Search competitors, reports..."
            className="w-80 bg-dark-800 border border-dark-600 rounded-lg px-4 py-2 text-sm text-white placeholder-dark-400 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
          />
          <span className="absolute right-3 top-1/2 -translate-y-1/2 text-dark-400">🔍</span>
        </div>
      </div>

      <div className="flex items-center gap-4">
        <div className="relative">
          <button
            onClick={() => setShowNotifications(!showNotifications)}
            className="relative p-2 text-dark-400 hover:text-white transition-colors"
          >
            <span className="text-xl">🔔</span>
            <span className="absolute -top-1 -right-1 w-5 h-5 bg-red-500 rounded-full text-xs text-white flex items-center justify-center">
              3
            </span>
          </button>

          {showNotifications && (
            <div className="absolute right-0 top-12 w-80 bg-dark-800 border border-dark-600 rounded-lg shadow-xl z-50">
              <div className="p-4 border-b border-dark-700">
                <h3 className="font-semibold text-white">Notifications</h3>
              </div>
              <div className="max-h-64 overflow-y-auto">
                <div className="p-4 border-b border-dark-700 hover:bg-dark-700">
                  <p className="text-sm text-white">Price change detected for Competitor A</p>
                  <p className="text-xs text-dark-400 mt-1">2 hours ago</p>
                </div>
                <div className="p-4 border-b border-dark-700 hover:bg-dark-700">
                  <p className="text-sm text-white">New report generated: Q2 Analysis</p>
                  <p className="text-xs text-dark-400 mt-1">5 hours ago</p>
                </div>
                <div className="p-4 hover:bg-dark-700">
                  <p className="text-sm text-white">Competitor B launched new product</p>
                  <p className="text-xs text-dark-400 mt-1">1 day ago</p>
                </div>
              </div>
              <div className="p-3 border-t border-dark-700">
                <button className="w-full text-sm text-primary-400 hover:text-primary-300">
                  View all notifications
                </button>
              </div>
            </div>
          )}
        </div>

        <div className="flex items-center gap-3 pl-4 border-l border-dark-700">
          <div className="w-9 h-9 bg-primary-600 rounded-full flex items-center justify-center">
            <span className="text-sm font-medium text-white">JD</span>
          </div>
          <div>
            <p className="text-sm font-medium text-white">John Doe</p>
            <p className="text-xs text-dark-400">john@company.com</p>
          </div>
        </div>
      </div>
    </header>
  );
}

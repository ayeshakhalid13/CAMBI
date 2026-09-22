import StatsCard from './StatsCard';
import CompetitorChart from './CompetitorChart';

const stats = [
  { title: 'Total Competitors', value: '47', change: '+12%', trend: 'up' as const, icon: '🏢' },
  { title: 'Active Reports', value: '23', change: '+8%', trend: 'up' as const, icon: '📋' },
  { title: 'Price Alerts', value: '156', change: '+24%', trend: 'up' as const, icon: '🔔' },
  { title: 'Market Changes', value: '89', change: '-5%', trend: 'down' as const, icon: '📈' },
];

const competitorData = [
  { name: 'Jan', competitors: 40, reports: 18 },
  { name: 'Feb', competitors: 42, reports: 20 },
  { name: 'Mar', competitors: 41, reports: 19 },
  { name: 'Apr', competitors: 44, reports: 22 },
  { name: 'May', competitors: 45, reports: 21 },
  { name: 'Jun', competitors: 47, reports: 23 },
];

const threatData = [
  { name: 'Low', value: 12, color: '#22c55e' },
  { name: 'Medium', value: 18, color: '#eab308' },
  { name: 'High', value: 11, color: '#f97316' },
  { name: 'Critical', value: 6, color: '#ef4444' },
];

const recentActivity = [
  { id: '1', text: 'Competitor A raised prices by 15%', time: '2 hours ago', type: 'pricing' },
  { id: '2', text: 'Competitor B launched new enterprise plan', time: '5 hours ago', type: 'product' },
  { id: '3', text: 'Report "Q2 Market Analysis" published', time: '1 day ago', type: 'report' },
  { id: '4', text: 'New competitor Competitor C added to tracking', time: '2 days ago', type: 'competitor' },
  { id: '5', text: 'Competitor D updated feature pricing', time: '3 days ago', type: 'pricing' },
];

export default function DashboardPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Dashboard</h1>
        <p className="text-dark-400 mt-1">Welcome back. Here's what's happening with your competitors.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((stat) => (
          <StatsCard key={stat.title} {...stat} />
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-dark-900 border border-dark-700 rounded-xl p-6">
          <h2 className="text-lg font-semibold text-white mb-4">Competitors & Reports Trend</h2>
          <CompetitorChart data={competitorData} />
        </div>

        <div className="bg-dark-900 border border-dark-700 rounded-xl p-6">
          <h2 className="text-lg font-semibold text-white mb-4">Threat Distribution</h2>
          <div className="space-y-3">
            {threatData.map((item) => (
              <div key={item.name} className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <div className="w-3 h-3 rounded-full" style={{ backgroundColor: item.color }} />
                  <span className="text-sm text-dark-300">{item.name}</span>
                </div>
                <div className="flex items-center gap-3">
                  <div className="w-24 bg-dark-700 rounded-full h-2">
                    <div
                      className="h-2 rounded-full"
                      style={{
                        width: `${(item.value / 47) * 100}%`,
                        backgroundColor: item.color,
                      }}
                    />
                  </div>
                  <span className="text-sm font-medium text-white w-8 text-right">{item.value}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-dark-900 border border-dark-700 rounded-xl p-6">
          <h2 className="text-lg font-semibold text-white mb-4">Recent Activity</h2>
          <div className="space-y-4">
            {recentActivity.map((activity) => (
              <div key={activity.id} className="flex items-start gap-3 pb-4 border-b border-dark-700 last:border-0 last:pb-0">
                <div className={`w-8 h-8 rounded-full flex items-center justify-center text-sm ${
                  activity.type === 'pricing'
                    ? 'bg-yellow-500/20 text-yellow-400'
                    : activity.type === 'product'
                    ? 'bg-blue-500/20 text-blue-400'
                    : activity.type === 'report'
                    ? 'bg-green-500/20 text-green-400'
                    : 'bg-purple-500/20 text-purple-400'
                }`}>
                  {activity.type === 'pricing' ? '💰' : activity.type === 'product' ? '🚀' : activity.type === 'report' ? '📄' : '🏢'}
                </div>
                <div className="flex-1">
                  <p className="text-sm text-white">{activity.text}</p>
                  <p className="text-xs text-dark-400 mt-1">{activity.time}</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-dark-900 border border-dark-700 rounded-xl p-6">
          <h2 className="text-lg font-semibold text-white mb-4">Top Competitors by Threat</h2>
          <div className="space-y-4">
            {[
              { name: 'Alpha Corp', threat: 92, level: 'Critical' },
              { name: 'Beta Inc', threat: 78, level: 'High' },
              { name: 'Gamma Ltd', threat: 65, level: 'High' },
              { name: 'Delta Co', threat: 45, level: 'Medium' },
              { name: 'Epsilon SA', threat: 32, level: 'Low' },
            ].map((competitor, index) => (
              <div key={competitor.name} className="flex items-center gap-4">
                <span className="text-sm font-medium text-dark-400 w-6">#{index + 1}</span>
                <div className="flex-1">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-sm font-medium text-white">{competitor.name}</span>
                    <span className={`text-xs px-2 py-0.5 rounded-full ${
                      competitor.level === 'Critical'
                        ? 'bg-red-500/20 text-red-400'
                        : competitor.level === 'High'
                        ? 'bg-orange-500/20 text-orange-400'
                        : competitor.level === 'Medium'
                        ? 'bg-yellow-500/20 text-yellow-400'
                        : 'bg-green-500/20 text-green-400'
                    }`}>
                      {competitor.level}
                    </span>
                  </div>
                  <div className="w-full bg-dark-700 rounded-full h-2">
                    <div
                      className={`h-2 rounded-full ${
                        competitor.level === 'Critical'
                          ? 'bg-red-500'
                          : competitor.level === 'High'
                          ? 'bg-orange-500'
                          : competitor.level === 'Medium'
                          ? 'bg-yellow-500'
                          : 'bg-green-500'
                      }`}
                      style={{ width: `${competitor.threat}%` }}
                    />
                  </div>
                </div>
                <span className="text-sm font-medium text-white w-10 text-right">{competitor.threat}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

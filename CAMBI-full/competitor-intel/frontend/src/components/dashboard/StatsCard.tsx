interface StatsCardProps {
  title: string;
  value: string;
  change: string;
  trend: 'up' | 'down';
  icon: string;
}

export default function StatsCard({ title, value, change, trend, icon }: StatsCardProps) {
  return (
    <div className="bg-dark-900 border border-dark-700 rounded-xl p-5 hover:border-dark-600 transition-colors">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-dark-400">{title}</p>
          <p className="text-2xl font-bold text-white mt-1">{value}</p>
        </div>
        <div className="w-10 h-10 bg-primary-600/20 rounded-lg flex items-center justify-center">
          <span className="text-xl">{icon}</span>
        </div>
      </div>
      <div className="mt-3 flex items-center gap-2">
        <span
          className={`text-sm font-medium ${
            trend === 'up' ? 'text-green-400' : 'text-red-400'
          }`}
        >
          {trend === 'up' ? '↑' : '↓'} {change}
        </span>
        <span className="text-xs text-dark-400">vs last month</span>
      </div>
    </div>
  );
}

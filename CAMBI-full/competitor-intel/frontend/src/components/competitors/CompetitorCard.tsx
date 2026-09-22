import { Link } from 'react-router-dom';
import { Competitor } from '../../types';

interface CompetitorCardProps {
  competitor: Competitor;
}

export default function CompetitorCard({ competitor }: CompetitorCardProps) {
  const threatColor = {
    low: 'bg-green-500/20 text-green-400',
    medium: 'bg-yellow-500/20 text-yellow-400',
    high: 'bg-orange-500/20 text-orange-400',
    critical: 'bg-red-500/20 text-red-400',
  }[competitor.threatLevel];

  const statusColor = {
    active: 'bg-green-500/20 text-green-400',
    inactive: 'bg-dark-500/20 text-dark-400',
    monitoring: 'bg-blue-500/20 text-blue-400',
  }[competitor.status];

  return (
    <Link
      to={`/competitors/${competitor.id}`}
      className="block bg-dark-900 border border-dark-700 rounded-xl p-5 hover:border-dark-500 transition-all hover:shadow-lg hover:shadow-dark-900/50"
    >
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-primary-600/20 rounded-lg flex items-center justify-center">
            <span className="text-lg font-bold text-primary-400">
              {competitor.name.charAt(0)}
            </span>
          </div>
          <div>
            <h3 className="font-semibold text-white">{competitor.name}</h3>
          </div>
        </div>
        <span className={`text-xs px-2 py-1 rounded-full ${threatColor}`}>
          {competitor.threatLevel}
        </span>
      </div>

      <p className="text-sm text-dark-300 mb-4 line-clamp-2">{competitor.description}</p>

      <div className="grid grid-cols-2 gap-3 mb-4">
        <div>
          <p className="text-xs text-dark-400">Industry</p>
          <p className="text-sm font-medium text-white">{competitor.industry}</p>
        </div>
        <div>
          <p className="text-xs text-dark-400">Employees</p>
          <p className="text-sm font-medium text-white">{competitor.employeeCount.toLocaleString()}</p>
        </div>
        <div>
          <p className="text-xs text-dark-400">Revenue</p>
          <p className="text-sm font-medium text-white">{competitor.estimatedRevenue}</p>
        </div>
        <div>
          <p className="text-xs text-dark-400">Threat Score</p>
          <div className="flex items-center gap-2">
            <div className="flex-1 bg-dark-700 rounded-full h-2">
              <div
                className={`h-2 rounded-full ${
                  competitor.riskScore >= 80
                    ? 'bg-red-500'
                    : competitor.riskScore >= 60
                    ? 'bg-orange-500'
                    : competitor.riskScore >= 40
                    ? 'bg-yellow-500'
                    : 'bg-green-500'
                }`}
                style={{ width: `${competitor.riskScore}%` }}
              />
            </div>
            <span className="text-sm font-medium text-white">{competitor.riskScore}</span>
          </div>
        </div>
      </div>

      <div className="flex items-center justify-between pt-3 border-t border-dark-700">
        <div className="flex gap-2">
          {competitor.tags.slice(0, 2).map((tag) => (
            <span key={tag} className="text-xs bg-dark-800 text-dark-300 px-2 py-1 rounded">
              {tag}
            </span>
          ))}
        </div>
        <span className={`text-xs px-2 py-1 rounded-full ${statusColor}`}>
          {competitor.status}
        </span>
      </div>
    </Link>
  );
}

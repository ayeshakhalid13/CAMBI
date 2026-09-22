import { Link } from 'react-router-dom';
import { Report } from '../../types';

interface ReportCardProps {
  report: Report;
}

export default function ReportCard({ report }: ReportCardProps) {
  const typeColor = {
    pricing: 'bg-yellow-500/20 text-yellow-400',
    product: 'bg-blue-500/20 text-blue-400',
    market: 'bg-green-500/20 text-green-400',
    custom: 'bg-purple-500/20 text-purple-400',
  }[report.type];

  const statusColor = {
    draft: 'bg-dark-500/20 text-dark-400',
    published: 'bg-green-500/20 text-green-400',
    archived: 'bg-orange-500/20 text-orange-400',
  }[report.status];

  return (
    <Link
      to={`/reports/${report.id}`}
      className="block bg-dark-900 border border-dark-700 rounded-xl p-5 hover:border-dark-500 transition-all hover:shadow-lg hover:shadow-dark-900/50"
    >
      <div className="flex items-start justify-between mb-3">
        <span className={`text-xs px-2 py-1 rounded-full ${typeColor}`}>
          {report.type}
        </span>
        <span className={`text-xs px-2 py-1 rounded-full ${statusColor}`}>
          {report.status}
        </span>
      </div>

      <h3 className="font-semibold text-white mb-2 line-clamp-2">{report.title}</h3>
      <p className="text-sm text-dark-300 mb-4 line-clamp-2">{report.summary}</p>

      <div className="flex items-center justify-between text-xs text-dark-400 pt-3 border-t border-dark-700">
        <span>{report.author}</span>
        <span>{new Date(report.createdAt).toLocaleDateString()}</span>
      </div>
    </Link>
  );
}

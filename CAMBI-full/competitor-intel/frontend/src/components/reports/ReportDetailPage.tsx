import { useParams, Link } from 'react-router-dom';
import Loading from '../common/Loading';
import Button from '../common/Button';

const mockReport = {
  id: '1',
  title: 'Q2 2024 Market Analysis',
  type: 'market' as const,
  status: 'published' as const,
  competitorIds: ['1', '2', '3'],
  author: 'John Doe',
  summary: 'Comprehensive analysis of market trends and competitor positioning for Q2 2024.',
  sections: [
    {
      id: 's1',
      title: 'Market Overview',
      content: 'The enterprise SaaS market continues to grow at 15% YoY, with total market size reaching $195 billion. Key trends include increased adoption of AI-powered analytics, consolidation among smaller players, and growing demand for integrated platforms.',
    },
    {
      id: 's2',
      title: 'Competitor Pricing Analysis',
      content: 'Average pricing across major competitors increased by 8% in Q2. Alpha Corp led the price increases with a 15% raise on their Enterprise plan. Beta Inc maintained competitive pricing while expanding their free tier features.',
    },
    {
      id: 's3',
      title: 'Product Launches',
      content: 'Notable product launches include Alpha Corp\'s new Analytics Pro platform with AI capabilities, Beta Inc\'s expanded payment processing features, and Gamma Ltd\'s marketplace integration tools.',
    },
    {
      id: 's4',
      title: 'Market Outlook',
      content: 'Expected market growth of 12-18% for H2 2024. Key opportunities exist in the mid-market segment where consolidation is creating gaps. Risk factors include potential regulatory changes and economic uncertainty.',
    },
  ],
  generatedAt: '2024-06-15T10:30:00Z',
  publishedAt: '2024-06-18T14:00:00Z',
  createdAt: '2024-06-15T10:30:00Z',
};

export default function ReportDetailPage() {
  const { id } = useParams();

  if (!id) return <Loading />;

  const report = mockReport;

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
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <Link to="/reports" className="text-dark-400 hover:text-white transition-colors">
          ← Back to Reports
        </Link>
      </div>

      <div className="bg-dark-900 border border-dark-700 rounded-xl p-6">
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <div className="flex items-center gap-3 mb-3">
              <span className={`text-xs px-2 py-1 rounded-full ${typeColor}`}>
                {report.type}
              </span>
              <span className={`text-xs px-2 py-1 rounded-full ${statusColor}`}>
                {report.status}
              </span>
            </div>
            <h1 className="text-2xl font-bold text-white">{report.title}</h1>
            <p className="text-dark-400 mt-2">{report.summary}</p>

            <div className="flex items-center gap-6 mt-4 text-sm text-dark-400">
              <span>Author: <span className="text-white">{report.author}</span></span>
              <span>Generated: <span className="text-white">{new Date(report.generatedAt).toLocaleDateString()}</span></span>
              {report.publishedAt && (
                <span>Published: <span className="text-white">{new Date(report.publishedAt).toLocaleDateString()}</span></span>
              )}
            </div>
          </div>

          <div className="flex gap-2">
            {report.status !== 'published' && (
              <Button>Publish</Button>
            )}
            <Button variant="secondary">Export PDF</Button>
            <Button variant="secondary">Edit</Button>
          </div>
        </div>
      </div>

      <div className="bg-dark-900 border border-dark-700 rounded-xl p-6">
        <h2 className="text-xl font-bold text-white mb-6">Report Sections</h2>
        <div className="space-y-8">
          {report.sections.map((section, index) => (
            <div key={section.id} className="border-l-2 border-primary-500 pl-6">
              <div className="flex items-center gap-3 mb-3">
                <span className="w-8 h-8 bg-primary-600/20 rounded-full flex items-center justify-center text-sm font-medium text-primary-400">
                  {index + 1}
                </span>
                <h3 className="text-lg font-semibold text-white">{section.title}</h3>
              </div>
              <p className="text-dark-300 leading-relaxed">{section.content}</p>
            </div>
          ))}
        </div>
      </div>

      <div className="bg-dark-900 border border-dark-700 rounded-xl p-6">
        <h2 className="text-xl font-bold text-white mb-4">Referenced Competitors</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {[
            { id: '1', name: 'Alpha Corp', industry: 'SaaS' },
            { id: '2', name: 'Beta Inc', industry: 'Fintech' },
            { id: '3', name: 'Gamma Ltd', industry: 'E-commerce' },
          ].filter((c) => report.competitorIds.includes(c.id)).map((competitor) => (
            <Link
              key={competitor.id}
              to={`/competitors/${competitor.id}`}
              className="bg-dark-800 border border-dark-700 rounded-lg p-4 hover:border-dark-500 transition-colors"
            >
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-primary-600/20 rounded-lg flex items-center justify-center">
                  <span className="text-lg font-bold text-primary-400">
                    {competitor.name.charAt(0)}
                  </span>
                </div>
                <div>
                  <h4 className="font-medium text-white">{competitor.name}</h4>
                  <p className="text-xs text-dark-400">{competitor.industry}</p>
                </div>
              </div>
            </Link>
          ))}
        </div>
      </div>

      <div className="bg-dark-900 border border-dark-700 rounded-xl p-6">
        <h2 className="text-xl font-bold text-white mb-4">Activity Log</h2>
        <div className="space-y-4">
          <div className="flex items-start gap-3">
            <div className="w-2 h-2 bg-green-400 rounded-full mt-2" />
            <div>
              <p className="text-sm text-white">Report published</p>
              <p className="text-xs text-dark-400">{new Date(report.publishedAt!).toLocaleString()}</p>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <div className="w-2 h-2 bg-blue-400 rounded-full mt-2" />
            <div>
              <p className="text-sm text-white">Report generated by {report.author}</p>
              <p className="text-xs text-dark-400">{new Date(report.generatedAt).toLocaleString()}</p>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <div className="w-2 h-2 bg-dark-400 rounded-full mt-2" />
            <div>
              <p className="text-sm text-white">Report created</p>
              <p className="text-xs text-dark-400">{new Date(report.createdAt).toLocaleString()}</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

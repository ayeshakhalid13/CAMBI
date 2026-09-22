import { useParams, Link } from 'react-router-dom';
import Loading from '../common/Loading';
import Button from '../common/Button';

const mockCompetitor = {
  id: '1',
  name: 'Alpha Corp',
  domain: 'alphacorp.com',
  industry: 'SaaS',
  threatLevel: 'critical' as const,
  status: 'active' as const,
  employeeCount: 500,
  estimatedRevenue: '$50M',
  riskScore: 92,
  tags: ['enterprise', 'cloud', 'ai', 'data'],
  description: 'Alpha Corp is a leading enterprise SaaS provider offering cloud-based solutions for data analytics and business intelligence. They have a strong presence in the Fortune 500 market and are rapidly expanding into AI-powered analytics.',
  foundedYear: 2015,
  headquarters: 'San Francisco, CA',
  lastUpdated: '2024-01-15',
  createdAt: '2024-01-01',
  socialMedia: {
    twitter: 'https://twitter.com/alphacorp',
    linkedin: 'https://linkedin.com/company/alphacorp',
    github: 'https://github.com/alphacorp',
  },
  pricing: [
    {
      id: 'p1',
      competitorId: '1',
      planName: 'Starter',
      price: 29,
      currency: 'USD',
      billingCycle: 'monthly' as const,
      features: ['5 users', '10GB storage', 'Basic analytics', 'Email support'],
      isPopular: false,
      lastChecked: '2024-01-15',
    },
    {
      id: 'p2',
      competitorId: '1',
      planName: 'Professional',
      price: 99,
      currency: 'USD',
      billingCycle: 'monthly' as const,
      features: ['25 users', '100GB storage', 'Advanced analytics', 'Priority support', 'API access'],
      isPopular: true,
      lastChecked: '2024-01-15',
    },
    {
      id: 'p3',
      competitorId: '1',
      planName: 'Enterprise',
      price: 299,
      currency: 'USD',
      billingCycle: 'monthly' as const,
      features: ['Unlimited users', '1TB storage', 'Custom analytics', 'Dedicated support', 'Custom integrations', 'SLA guarantee'],
      isPopular: false,
      lastChecked: '2024-01-15',
    },
  ],
  products: [
    {
      id: 'prod1',
      name: 'Analytics Pro',
      description: 'Advanced data analytics platform with AI-powered insights',
      category: 'Analytics',
      launchDate: '2022-03-15',
      url: 'https://alphacorp.com/analytics-pro',
    },
    {
      id: 'prod2',
      name: 'CloudSuite',
      description: 'Enterprise cloud infrastructure management',
      category: 'Cloud',
      launchDate: '2023-01-20',
      url: 'https://alphacorp.com/cloudsuite',
    },
    {
      id: 'prod3',
      name: 'DataShield',
      description: 'Data security and compliance platform',
      category: 'Security',
      launchDate: '2023-06-10',
      url: 'https://alphacorp.com/datashield',
    },
  ],
};

export default function CompetitorDetailPage() {
  const { id } = useParams();

  if (!id) return <Loading />;

  const competitor = mockCompetitor;

  const threatColor = {
    low: 'bg-green-500/20 text-green-400',
    medium: 'bg-yellow-500/20 text-yellow-400',
    high: 'bg-orange-500/20 text-orange-400',
    critical: 'bg-red-500/20 text-red-400',
  }[competitor.threatLevel];

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <Link to="/competitors" className="text-dark-400 hover:text-white transition-colors">
          ← Back
        </Link>
      </div>

      <div className="bg-dark-900 border border-dark-700 rounded-xl p-6">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-4">
            <div className="w-16 h-16 bg-primary-600/20 rounded-xl flex items-center justify-center">
              <span className="text-2xl font-bold text-primary-400">
                {competitor.name.charAt(0)}
              </span>
            </div>
            <div>
              <h1 className="text-2xl font-bold text-white">{competitor.name}</h1>
              <p className="text-dark-400">{competitor.domain}</p>
              <div className="flex items-center gap-2 mt-2">
                <span className={`text-xs px-2 py-1 rounded-full ${threatColor}`}>
                  {competitor.threatLevel}
                </span>
                <span className="text-xs bg-dark-800 text-dark-300 px-2 py-1 rounded">
                  {competitor.industry}
                </span>
                <span className="text-xs bg-dark-800 text-dark-300 px-2 py-1 rounded">
                  {competitor.status}
                </span>
              </div>
            </div>
          </div>
          <div className="flex gap-2">
            <Button variant="secondary">Edit</Button>
            <Button>Generate Report</Button>
          </div>
        </div>

        <p className="mt-4 text-dark-300">{competitor.description}</p>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-6">
          <div>
            <p className="text-sm text-dark-400">Founded</p>
            <p className="text-lg font-semibold text-white">{competitor.foundedYear}</p>
          </div>
          <div>
            <p className="text-sm text-dark-400">Headquarters</p>
            <p className="text-lg font-semibold text-white">{competitor.headquarters}</p>
          </div>
          <div>
            <p className="text-sm text-dark-400">Employees</p>
            <p className="text-lg font-semibold text-white">{competitor.employeeCount.toLocaleString()}</p>
          </div>
          <div>
            <p className="text-sm text-dark-400">Revenue</p>
            <p className="text-lg font-semibold text-white">{competitor.estimatedRevenue}</p>
          </div>
        </div>

        <div className="mt-6">
          <p className="text-sm text-dark-400 mb-2">Threat Score</p>
          <div className="flex items-center gap-4">
            <div className="flex-1 bg-dark-700 rounded-full h-4">
              <div
                className={`h-4 rounded-full ${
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
            <span className="text-2xl font-bold text-white">{competitor.riskScore}/100</span>
          </div>
        </div>

        <div className="mt-6">
          <p className="text-sm text-dark-400 mb-2">Tags</p>
          <div className="flex flex-wrap gap-2">
            {competitor.tags.map((tag) => (
              <span key={tag} className="text-sm bg-dark-800 text-dark-300 px-3 py-1 rounded-lg">
                {tag}
              </span>
            ))}
          </div>
        </div>
      </div>

      <div className="bg-dark-900 border border-dark-700 rounded-xl p-6">
        <h2 className="text-xl font-bold text-white mb-4">Pricing Plans</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {competitor.pricing.map((plan) => (
            <div
              key={plan.id}
              className={`rounded-xl p-5 border ${
                plan.isPopular
                  ? 'border-primary-500 bg-primary-600/10'
                  : 'border-dark-700 bg-dark-800'
              }`}
            >
              {plan.isPopular && (
                <span className="text-xs bg-primary-500 text-white px-2 py-1 rounded mb-2 inline-block">
                  Most Popular
                </span>
              )}
              <h3 className="text-lg font-semibold text-white">{plan.planName}</h3>
              <div className="mt-2">
                <span className="text-3xl font-bold text-white">${plan.price}</span>
                <span className="text-dark-400">/{plan.billingCycle}</span>
              </div>
              <ul className="mt-4 space-y-2">
                {plan.features.map((feature, idx) => (
                  <li key={idx} className="text-sm text-dark-300 flex items-center gap-2">
                    <span className="text-green-400">✓</span>
                    {feature}
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </div>

      <div className="bg-dark-900 border border-dark-700 rounded-xl p-6">
        <h2 className="text-xl font-bold text-white mb-4">Products</h2>
        <div className="space-y-4">
          {competitor.products.map((product) => (
            <div key={product.id} className="bg-dark-800 rounded-lg p-4 border border-dark-700">
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="font-semibold text-white">{product.name}</h3>
                  <p className="text-sm text-dark-400 mt-1">{product.description}</p>
                </div>
                <span className="text-xs bg-dark-700 text-dark-300 px-2 py-1 rounded">
                  {product.category}
                </span>
              </div>
              {product.launchDate && (
                <p className="text-xs text-dark-400 mt-3">
                  Launched: {new Date(product.launchDate).toLocaleDateString()}
                </p>
              )}
            </div>
          ))}
        </div>
      </div>

      <div className="bg-dark-900 border border-dark-700 rounded-xl p-6">
        <h2 className="text-xl font-bold text-white mb-4">Social Media</h2>
        <div className="flex gap-4">
          {competitor.socialMedia.twitter && (
            <a href={competitor.socialMedia.twitter} target="_blank" rel="noopener noreferrer" className="text-dark-400 hover:text-blue-400 transition-colors">
              Twitter
            </a>
          )}
          {competitor.socialMedia.linkedin && (
            <a href={competitor.socialMedia.linkedin} target="_blank" rel="noopener noreferrer" className="text-dark-400 hover:text-blue-400 transition-colors">
              LinkedIn
            </a>
          )}
          {competitor.socialMedia.github && (
            <a href={competitor.socialMedia.github} target="_blank" rel="noopener noreferrer" className="text-dark-400 hover:text-white transition-colors">
              GitHub
            </a>
          )}
        </div>
      </div>
    </div>
  );
}

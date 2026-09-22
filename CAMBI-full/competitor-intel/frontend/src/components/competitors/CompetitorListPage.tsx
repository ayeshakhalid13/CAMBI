import { useState } from 'react';
import CompetitorCard from './CompetitorCard';
import Button from '../common/Button';
import Input from '../common/Input';
import Loading from '../common/Loading';
import Modal from '../common/Modal';
import { useCompetitors, useCreateCompetitor } from '../../hooks/useCompetitors';

const industries = ['All', 'SaaS', 'E-commerce', 'Fintech', 'Healthcare', 'Education'];
const threatLevels = ['All', 'Low', 'Medium', 'High', 'Critical'];

const mockCompetitors = [
  {
    id: '1',
    name: 'Alpha Corp',
    domain: 'alphacorp.com',
    industry: 'SaaS',
    threatLevel: 'critical' as const,
    status: 'active' as const,
    employeeCount: 500,
    estimatedRevenue: '$50M',
    riskScore: 92,
    tags: ['enterprise', 'cloud'],
    description: 'Major enterprise SaaS provider',
    foundedYear: 2015,
    headquarters: 'San Francisco, CA',
    pricing: [],
    products: [],
    socialMedia: {},
    lastUpdated: '2024-01-15',
    createdAt: '2024-01-01',
  },
  {
    id: '2',
    name: 'Beta Inc',
    domain: 'betainc.io',
    industry: 'Fintech',
    threatLevel: 'high' as const,
    status: 'active' as const,
    employeeCount: 250,
    estimatedRevenue: '$30M',
    riskScore: 78,
    tags: ['payments', 'fintech'],
    description: 'Fast-growing fintech startup',
    foundedYear: 2018,
    headquarters: 'New York, NY',
    pricing: [],
    products: [],
    socialMedia: {},
    lastUpdated: '2024-01-14',
    createdAt: '2024-01-01',
  },
  {
    id: '3',
    name: 'Gamma Ltd',
    domain: 'gammaltd.com',
    industry: 'E-commerce',
    threatLevel: 'high' as const,
    status: 'active' as const,
    employeeCount: 1000,
    estimatedRevenue: '$100M',
    riskScore: 65,
    tags: ['marketplace', 'retail'],
    description: 'Leading e-commerce platform',
    foundedYear: 2012,
    headquarters: 'Seattle, WA',
    pricing: [],
    products: [],
    socialMedia: {},
    lastUpdated: '2024-01-13',
    createdAt: '2024-01-01',
  },
  {
    id: '4',
    name: 'Delta Co',
    domain: 'deltaco.io',
    industry: 'Education',
    threatLevel: 'medium' as const,
    status: 'monitoring' as const,
    employeeCount: 150,
    estimatedRevenue: '$10M',
    riskScore: 45,
    tags: ['edtech', 'lms'],
    description: 'EdTech learning management system',
    foundedYear: 2020,
    headquarters: 'Austin, TX',
    pricing: [],
    products: [],
    socialMedia: {},
    lastUpdated: '2024-01-12',
    createdAt: '2024-01-01',
  },
  {
    id: '5',
    name: 'Epsilon SA',
    domain: 'epsilon-sa.com',
    industry: 'Healthcare',
    threatLevel: 'low' as const,
    status: 'active' as const,
    employeeCount: 80,
    estimatedRevenue: '$5M',
    riskScore: 32,
    tags: ['healthtech', 'saas'],
    description: 'Healthcare analytics platform',
    foundedYear: 2021,
    headquarters: 'Boston, MA',
    pricing: [],
    products: [],
    socialMedia: {},
    lastUpdated: '2024-01-11',
    createdAt: '2024-01-01',
  },
];

export default function CompetitorListPage() {
  const [search, setSearch] = useState('');
  const [industry, setIndustry] = useState('All');
  const [threatLevel, setThreatLevel] = useState('All');
  const [showAddModal, setShowAddModal] = useState(false);
  const [newCompetitor, setNewCompetitor] = useState({
    name: '',
    domain: '',
    industry: '',
    description: '',
  });

  const createMutation = useCreateCompetitor();

  const filteredCompetitors = mockCompetitors.filter((c) => {
    const matchesSearch = c.name.toLowerCase().includes(search.toLowerCase()) ||
      c.domain.toLowerCase().includes(search.toLowerCase());
    const matchesIndustry = industry === 'All' || c.industry === industry;
    const matchesThreat = threatLevel === 'All' || c.threatLevel === threatLevel.toLowerCase();
    return matchesSearch && matchesIndustry && matchesThreat;
  });

  const handleAddCompetitor = () => {
    createMutation.mutate(newCompetitor as any, {
      onSuccess: () => {
        setShowAddModal(false);
        setNewCompetitor({ name: '', domain: '', industry: '', description: '' });
      },
    });
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Competitors</h1>
          <p className="text-dark-400 mt-1">Track and analyze your competitors</p>
        </div>
        <Button onClick={() => setShowAddModal(true)}>+ Add Competitor</Button>
      </div>

      <div className="flex flex-wrap gap-4 items-center">
        <div className="flex-1 min-w-[200px]">
          <Input
            placeholder="Search competitors..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        <select
          value={industry}
          onChange={(e) => setIndustry(e.target.value)}
          className="bg-dark-800 border border-dark-600 rounded-lg px-4 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-primary-500"
        >
          {industries.map((i) => (
            <option key={i} value={i}>
              {i === 'All' ? 'All Industries' : i}
            </option>
          ))}
        </select>

        <select
          value={threatLevel}
          onChange={(e) => setThreatLevel(e.target.value)}
          className="bg-dark-800 border border-dark-600 rounded-lg px-4 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-primary-500"
        >
          {threatLevels.map((l) => (
            <option key={l} value={l}>
              {l === 'All' ? 'All Threat Levels' : l}
            </option>
          ))}
        </select>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {filteredCompetitors.map((competitor) => (
          <CompetitorCard key={competitor.id} competitor={competitor} />
        ))}
      </div>

      {filteredCompetitors.length === 0 && (
        <div className="text-center py-12">
          <p className="text-dark-400">No competitors found matching your criteria.</p>
        </div>
      )}

      <Modal isOpen={showAddModal} onClose={() => setShowAddModal(false)} title="Add Competitor">
        <div className="space-y-4">
          <Input
            label="Company Name"
            value={newCompetitor.name}
            onChange={(e) => setNewCompetitor({ ...newCompetitor, name: e.target.value })}
            placeholder="Enter company name"
          />
          <Input
            label="Domain"
            value={newCompetitor.domain}
            onChange={(e) => setNewCompetitor({ ...newCompetitor, domain: e.target.value })}
            placeholder="example.com"
          />
          <div>
            <label className="block text-sm font-medium text-dark-300 mb-1">Industry</label>
            <select
              value={newCompetitor.industry}
              onChange={(e) => setNewCompetitor({ ...newCompetitor, industry: e.target.value })}
              className="w-full bg-dark-800 border border-dark-600 rounded-lg px-4 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-primary-500"
            >
              <option value="">Select industry</option>
              <option value="SaaS">SaaS</option>
              <option value="E-commerce">E-commerce</option>
              <option value="Fintech">Fintech</option>
              <option value="Healthcare">Healthcare</option>
              <option value="Education">Education</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-dark-300 mb-1">Description</label>
            <textarea
              value={newCompetitor.description}
              onChange={(e) => setNewCompetitor({ ...newCompetitor, description: e.target.value })}
              className="w-full bg-dark-800 border border-dark-600 rounded-lg px-4 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-primary-500 h-24 resize-none"
              placeholder="Brief description of the competitor"
            />
          </div>
          <div className="flex justify-end gap-3 pt-4">
            <Button variant="secondary" onClick={() => setShowAddModal(false)}>
              Cancel
            </Button>
            <Button onClick={handleAddCompetitor} disabled={createMutation.isLoading}>
              {createMutation.isLoading ? 'Adding...' : 'Add Competitor'}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

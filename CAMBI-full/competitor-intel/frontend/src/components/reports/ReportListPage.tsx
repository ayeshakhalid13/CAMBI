import { useState } from 'react';
import ReportCard from './ReportCard';
import Button from '../common/Button';
import Input from '../common/Input';
import Modal from '../common/Modal';

const mockReports = [
  {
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
        content: 'The market continues to grow at 15% YoY with increased competition in the enterprise segment.',
      },
      {
        id: 's2',
        title: 'Competitor Pricing',
        content: 'Average pricing increased by 8% across all major competitors.',
      },
    ],
    generatedAt: '2024-06-15',
    publishedAt: '2024-06-18',
    createdAt: '2024-06-15',
  },
  {
    id: '2',
    title: 'Competitor A Pricing Analysis',
    type: 'pricing' as const,
    status: 'published' as const,
    competitorIds: ['1'],
    author: 'Jane Smith',
    summary: 'Detailed analysis of Alpha Corp pricing changes and market impact.',
    sections: [
      {
        id: 's3',
        title: 'Price History',
        content: 'Alpha Corp has increased prices by 15% in the last quarter.',
      },
    ],
    generatedAt: '2024-06-10',
    publishedAt: '2024-06-12',
    createdAt: '2024-06-10',
  },
  {
    id: '3',
    title: 'Beta Inc Product Launch Report',
    type: 'product' as const,
    status: 'draft' as const,
    competitorIds: ['2'],
    author: 'John Doe',
    summary: 'Analysis of Beta Inc new product launch and potential market impact.',
    sections: [
      {
        id: 's4',
        title: 'Product Overview',
        content: 'Beta Inc launched a new fintech product targeting SMBs.',
      },
    ],
    generatedAt: '2024-06-20',
    createdAt: '2024-06-20',
  },
  {
    id: '4',
    title: 'Competitive Landscape Summary',
    type: 'custom' as const,
    status: 'archived' as const,
    competitorIds: ['1', '2', '3', '4', '5'],
    author: 'Jane Smith',
    summary: 'Annual summary of the competitive landscape and key findings.',
    sections: [],
    generatedAt: '2024-01-15',
    publishedAt: '2024-01-20',
    createdAt: '2024-01-15',
  },
];

const reportTypes = ['All', 'pricing', 'product', 'market', 'custom'];
const reportStatuses = ['All', 'draft', 'published', 'archived'];

export default function ReportListPage() {
  const [search, setSearch] = useState('');
  const [type, setType] = useState('All');
  const [status, setStatus] = useState('All');
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newReport, setNewReport] = useState({
    title: '',
    type: 'market',
    summary: '',
  });

  const filteredReports = mockReports.filter((r) => {
    const matchesSearch = r.title.toLowerCase().includes(search.toLowerCase()) ||
      r.author.toLowerCase().includes(search.toLowerCase());
    const matchesType = type === 'All' || r.type === type;
    const matchesStatus = status === 'All' || r.status === status;
    return matchesSearch && matchesType && matchesStatus;
  });

  const handleCreateReport = () => {
    console.log('Creating report:', newReport);
    setShowCreateModal(false);
    setNewReport({ title: '', type: 'market', summary: '' });
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Reports</h1>
          <p className="text-dark-400 mt-1">View and manage your intelligence reports</p>
        </div>
        <Button onClick={() => setShowCreateModal(true)}>+ New Report</Button>
      </div>

      <div className="flex flex-wrap gap-4 items-center">
        <div className="flex-1 min-w-[200px]">
          <Input
            placeholder="Search reports..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        <select
          value={type}
          onChange={(e) => setType(e.target.value)}
          className="bg-dark-800 border border-dark-600 rounded-lg px-4 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-primary-500"
        >
          {reportTypes.map((t) => (
            <option key={t} value={t}>
              {t === 'All' ? 'All Types' : t.charAt(0).toUpperCase() + t.slice(1)}
            </option>
          ))}
        </select>

        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          className="bg-dark-800 border border-dark-600 rounded-lg px-4 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-primary-500"
        >
          {reportStatuses.map((s) => (
            <option key={s} value={s}>
              {s === 'All' ? 'All Statuses' : s.charAt(0).toUpperCase() + s.slice(1)}
            </option>
          ))}
        </select>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {filteredReports.map((report) => (
          <ReportCard key={report.id} report={report} />
        ))}
      </div>

      {filteredReports.length === 0 && (
        <div className="text-center py-12">
          <p className="text-dark-400">No reports found matching your criteria.</p>
        </div>
      )}

      <Modal isOpen={showCreateModal} onClose={() => setShowCreateModal(false)} title="Create New Report">
        <div className="space-y-4">
          <Input
            label="Report Title"
            value={newReport.title}
            onChange={(e) => setNewReport({ ...newReport, title: e.target.value })}
            placeholder="Enter report title"
          />
          <div>
            <label className="block text-sm font-medium text-dark-300 mb-1">Report Type</label>
            <select
              value={newReport.type}
              onChange={(e) => setNewReport({ ...newReport, type: e.target.value })}
              className="w-full bg-dark-800 border border-dark-600 rounded-lg px-4 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-primary-500"
            >
              <option value="market">Market Analysis</option>
              <option value="pricing">Pricing Analysis</option>
              <option value="product">Product Analysis</option>
              <option value="custom">Custom Report</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-dark-300 mb-1">Summary</label>
            <textarea
              value={newReport.summary}
              onChange={(e) => setNewReport({ ...newReport, summary: e.target.value })}
              className="w-full bg-dark-800 border border-dark-600 rounded-lg px-4 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-primary-500 h-24 resize-none"
              placeholder="Brief summary of the report"
            />
          </div>
          <div className="flex justify-end gap-3 pt-4">
            <Button variant="secondary" onClick={() => setShowCreateModal(false)}>
              Cancel
            </Button>
            <Button onClick={handleCreateReport}>
              Create Report
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

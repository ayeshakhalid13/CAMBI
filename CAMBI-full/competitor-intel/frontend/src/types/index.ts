export interface Competitor {
  id: string;
  name: string;
  domain: string;
  description: string;
  industry: string;
  foundedYear: number;
  headquarters: string;
  employeeCount: number;
  estimatedRevenue: string;
  logo?: string;
  tags: string[];
  riskScore: number;
  threatLevel: 'low' | 'medium' | 'high' | 'critical';
  status: 'active' | 'inactive' | 'monitoring';
  pricing: Pricing[];
  products: Product[];
  socialMedia: SocialMedia;
  lastUpdated: string;
  createdAt: string;
}

export interface Pricing {
  id: string;
  competitorId: string;
  planName: string;
  price: number;
  currency: string;
  billingCycle: 'monthly' | 'annual' | 'one-time';
  features: string[];
  isPopular: boolean;
  lastChecked: string;
}

export interface Product {
  id: string;
  name: string;
  description: string;
  category: string;
  launchDate?: string;
  url?: string;
}

export interface SocialMedia {
  twitter?: string;
  linkedin?: string;
  facebook?: string;
  github?: string;
}

export interface Report {
  id: string;
  title: string;
  type: 'pricing' | 'product' | 'market' | 'custom';
  status: 'draft' | 'published' | 'archived';
  competitorIds: string[];
  author: string;
  summary: string;
  sections: ReportSection[];
  generatedAt: string;
  publishedAt?: string;
  createdAt: string;
}

export interface ReportSection {
  id: string;
  title: string;
  content: string;
  chartData?: ChartDataPoint[];
}

export interface ChartDataPoint {
  name: string;
  value: number;
  [key: string]: string | number;
}

export interface User {
  id: string;
  email: string;
  name: string;
  role: 'admin' | 'analyst' | 'viewer';
  avatar?: string;
  company: string;
  createdAt: string;
}

export interface DashboardStats {
  totalCompetitors: number;
  activeReports: number;
  alertsCount: number;
  monthlyChanges: number;
  competitorsTrend: ChartDataPoint[];
  pricingTrend: ChartDataPoint[];
  threatsByLevel: ChartDataPoint[];
}

export interface PaginatedResponse<T> {
  data: T[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
}

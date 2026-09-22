'use client'

import { useState } from 'react'
import { Sidebar } from '@/components/layout/Sidebar'
import { Header } from '@/components/layout/Header'
import { ResponsiveGrid } from '@/components/layout/ResponsiveGrid'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card'

// ─── Stat card data ──────────────────────────────────────────
const stats = [
  { label: 'Tracked Competitors', value: '24', change: '+3 this month', up: true },
  { label: 'Reports Generated', value: '142', change: '+18 this week', up: true },
  { label: 'Active Alerts', value: '7', change: '2 urgent', up: false },
  { label: 'Intelligence Score', value: '87', change: '+5 pts', up: true },
]

// ─── Dashboard page ──────────────────────────────────────────
export default function DashboardPage() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)

  return (
    <div className="min-h-screen bg-gray-50">
      <Sidebar
        collapsed={sidebarCollapsed}
        onToggle={() => setSidebarCollapsed(!sidebarCollapsed)}
      />
      <Header
        sidebarCollapsed={sidebarCollapsed}
        onToggleSidebar={() => setSidebarCollapsed(!sidebarCollapsed)}
      />

      {/* Main content area — offset by sidebar + header */}
      <main
        className="pt-24 px-6 pb-10 transition-all duration-200"
        style={{
          marginLeft: sidebarCollapsed
            ? 'var(--sidebar-collapsed-width)'
            : 'var(--sidebar-width)',
        }}
      >
        {/* Page heading */}
        <div className="mb-8">
          <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-sm text-gray-500 mt-1">
            Overview of your competitor intelligence activity
          </p>
        </div>

        {/* Stat cards — responsive grid */}
        <ResponsiveGrid columns={{ lg: 4 }}>
          {stats.map((stat) => (
            <Card key={stat.label}>
              <CardContent>
                <p className="text-sm text-gray-500">{stat.label}</p>
                <p className="text-3xl font-bold text-gray-900 mt-1">{stat.value}</p>
                <p
                  className={`text-xs mt-2 ${
                    stat.up ? 'text-green-600' : 'text-amber-600'
                  }`}
                >
                  {stat.change}
                </p>
              </CardContent>
            </Card>
          ))}
        </ResponsiveGrid>

        {/* Two-column section */}
        <div className="mt-8 grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Recent activity — spans 2 cols */}
          <Card className="lg:col-span-2">
            <CardHeader>
              <CardTitle>Recent Activity</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {[
                  { time: '2 min ago', text: 'New pricing change detected for Acme Corp' },
                  { time: '18 min ago', text: 'Weekly report generated for SaaS competitors' },
                  { time: '1 hour ago', text: 'Alert: Competitor launched new feature' },
                  { time: '3 hours ago', text: 'Scraping job completed — 12 pages processed' },
                ].map((item) => (
                  <div
                    key={item.text}
                    className="flex items-start gap-3 pb-3 border-b border-gray-100 last:border-0 last:pb-0"
                  >
                    <span className="w-2 h-2 mt-1.5 rounded-full bg-brand-400 flex-shrink-0" />
                    <div>
                      <p className="text-sm text-gray-700">{item.text}</p>
                      <p className="text-xs text-gray-400 mt-0.5">{item.time}</p>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Quick actions */}
          <Card>
            <CardHeader>
              <CardTitle>Quick Actions</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                {[
                  { label: 'Add Competitor', href: '/competitors/new' },
                  { label: 'Generate Report', href: '/reports/new' },
                  { label: 'View Alerts', href: '/alerts' },
                  { label: 'Search Intelligence', href: '/intelligence' },
                ].map((action) => (
                  <a
                    key={action.label}
                    href={action.href}
                    className="flex items-center justify-between px-4 py-3 rounded-lg border border-gray-200 text-sm font-medium text-gray-700 hover:bg-gray-50 hover:border-gray-300 transition-colors"
                  >
                    {action.label}
                    <svg className="w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 5l7 7-7 7" />
                    </svg>
                  </a>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  )
}

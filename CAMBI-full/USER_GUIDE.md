# Competitor Intelligence Platform — User Guide

**Version:** 1.0  
**Last Updated:** 2026-06-19  
**Audience:** SaaS customers, product managers, competitive analysts

---

## 1. Getting Started

### 1.1 Accessing Your Account

1. Navigate to your company's dashboard URL (provided during onboarding)
2. Log in with your email and password
3. You'll land on the **Competitor Dashboard** — your home for all competitive intelligence

### 1.2 First-Time Setup

**Add your competitors:**

1. Click **+ Add Competitor** in the left sidebar
2. Enter competitor name or website URL
3. Platform auto-detects data sources (pricing pages, job boards, social profiles, news feeds)
4. Click **Confirm & Monitor** to begin tracking

The system will immediately begin collecting data and can take 2–4 hours to populate initial reports.

### 1.3 User Roles & Permissions

| Role | Permissions |
|------|-------------|
| **Admin** | Add/remove competitors, manage team, view all reports, configure data sources |
| **Analyst** | View all reports, add competitors (requires admin approval), export data |
| **Viewer** | Read-only access to reports and dashboards |

Contact your account admin to adjust roles.

---

## 2. Core Features

### 2.1 Competitor Profiles

Each competitor has a profile card showing:

- **Basic Info:** Company name, website, founding date, last data refresh
- **Pricing Model:** Current pricing tiers, pricing history, monthly changes detected
- **Product Status:** Recent features launched, product changes over time
- **Hiring Signals:** New job postings, headcount trends, team growth
- **News & Mentions:** Recent news, press releases, social media activity
- **Market Sentiment:** Extracted from news and social analysis

**To view a competitor profile:**
1. Click on competitor name from the dashboard
2. Scroll through sections or use the **Jump to** menu
3. Click any data point to see historical context or source

### 2.2 Competitor Reports

Generate custom reports by:

1. Select **New Report** from the top menu
2. Choose competitors to include (single or group comparison)
3. Select date range (last 30 days, quarter, custom)
4. Choose report type:
   - **Pricing Comparison** — side-by-side pricing analysis, changes detected
   - **Product Overview** — feature matrix, recent launches, roadmap indicators
   - **Hiring & Growth** — headcount trends, department expansions, senior hires
   - **Market Positioning** — sentiment, messaging, positioning changes
   - **Executive Summary** — all of the above in one narrative report

5. Click **Generate Report**

Reports generate in **<2 minutes** for up to 20 competitors. You'll see a notification when ready.

### 2.3 Report Viewing & Exports

**In the report:**
- Hover over any section to see data freshness and source
- Click **Show Sources** to see underlying data (scraped websites, news articles, etc.)
- Footnotes explain AI analysis methodology

**Export options:**
- **PDF:** Formatted for presentation (includes charts, summary)
- **CSV:** Raw data for spreadsheet analysis
- **Email:** Send report to team members (requires sharing permissions)

### 2.4 Historical Tracking

View how competitors have changed over time:

1. Click **Trends** on any competitor profile
2. Select a metric (pricing, headcount, product changes, sentiment)
3. See timeline of changes with dates and details
4. Export trend data as CSV

---

## 3. Dashboard & Organization

### 3.1 Main Dashboard

The dashboard shows:

- **Competitor List:** All tracked competitors with status icons (green = fresh data, yellow = 12+ hrs old)
- **Key Alerts:** Price changes, major job postings, press releases
- **Quick Stats:** Total competitors, reports generated this month, latest update time
- **Watchlist:** Competitors you've flagged for closer monitoring

### 3.2 Creating Watchlists

Organize competitors into groups:

1. Click **+ New Watchlist**
2. Name it (e.g., "Direct Competitors," "Growth-Stage SaaS")
3. Add competitors to the watchlist
4. Watchlists appear in the sidebar for quick access

### 3.3 Alerts & Notifications

Set alerts for specific events:

1. Go to **Settings > Alerts**
2. Choose alert type:
   - Price change (any, or threshold-based)
   - New product feature launched
   - Significant hiring (e.g., 10+ new jobs posted)
   - Press release or news mention
3. Select competitors and frequency (real-time, daily digest, weekly)
4. Alerts arrive via email and in-app notification

---

## 4. Data & Compliance

### 4.1 Data Freshness

Data updates on this schedule:

- **Pricing & Product:** Daily (checked 8am UTC)
- **Job Postings:** Daily (checked 2pm UTC)
- **News & Social:** Real-time (updated as stories break)
- **Market Sentiment:** Weekly (updated Mondays 10am UTC)

You can manually trigger a refresh by clicking the **Refresh** button on any competitor profile (refreshes happen once per 4 hours per competitor).

### 4.2 Data Sources

The platform monitors:

- Company websites (pricing pages, product docs, job careers pages)
- Job boards (LinkedIn, Glassdoor, Indeed, industry-specific boards)
- News APIs (TechCrunch, VentureBeat, mainstream business news)
- Social media (LinkedIn, Twitter/X, relevant industry forums)
- Public APIs (CrunchBase, G2, industry-specific data providers)

All data is publicly available; we do not scrape private or protected content.

### 4.3 Data Privacy & Retention

- **Your data:** Always encrypted at rest and in transit
- **Retention:** Reports and historical data retained per your plan (1 year / 3 years / indefinite)
- **Deletion:** Request data deletion anytime; processing within 30 days
- **Export:** You own your data; export anytime in CSV or PDF format
- **Compliance:** GDPR, CCPA, SOC 2 Type II compliant

For detailed compliance info, see [Data Privacy Policy](#).

---

## 5. Team & Admin

### 5.1 Managing Team Members

**Add a team member (Admin only):**

1. Go to **Settings > Team**
2. Click **+ Invite Member**
3. Enter email, select role (Admin, Analyst, Viewer)
4. Click **Send Invite**
5. Teammate receives email; accepts and sets password

**Remove a team member:**
1. Go to **Settings > Team**
2. Click **Remove** next to teammate name
3. Confirm removal (they lose access immediately)

### 5.2 Billing & Plan Management

View or change your plan:

1. Go to **Settings > Billing**
2. Current plan shows: tier name, next billing date, monthly cost
3. Click **Upgrade** to change tiers or add seats
4. View invoices under **Billing History**

---

## 6. Troubleshooting & FAQ

### Why is competitor data not updating?

**Most common reasons:**
- Competitor website is down or blocking scrapers
- Data source (job board, news API) temporarily unavailable
- Scheduled update hasn't run yet (can take up to 24 hours)

**To troubleshoot:**
1. Go to competitor profile
2. Click **Data Status** to see last successful update and any errors
3. Click **Manual Refresh** to trigger immediate update
4. If issue persists after 24 hours, contact support

### Can I compare more than 10 competitors in one report?

Yes. The platform supports up to 50 competitors per report, but reports with 10+ competitors may take 3–5 minutes to generate. For best readability, we recommend comparing 3–7 at a time.

### How accurate is the AI analysis?

Reports use Claude 3.5 Sonnet for analysis. Each report includes confidence scores (low/medium/high) for key findings. Analysis is grounded in publicly available data; we flag speculative conclusions. On benchmark test data, accuracy is >95%.

### Can I schedule automated reports?

Yes (Enterprise plan only). Go to **Reports > Schedules**, set frequency (weekly, monthly), and reports auto-generate and email on schedule.

### How do I export reports for presentations?

Use the **PDF export** button on any report. PDFs include visualizations, summary sections, and source attribution. Format is presentation-ready.

---

## 7. Contact & Support

**Email Support:** support@competitorintel.io  
**Response Time:** <4 hours (business hours)

**Help Center:** [help.competitorintel.io](#)  
**Status Page:** [status.competitorintel.io](#)

---

**Questions or feedback?** Reply to this email or visit Help > Feedback in your dashboard.

#!/bin/bash

set -e

API_URL="${PAPERCLIP_API_URL}"
COMPANY_ID="${PAPERCLIP_COMPANY_ID}"
API_KEY="${PAPERCLIP_API_KEY}"
CEO_ID="c076f647-5fc6-4263-900b-b53de87ce3cc"
ISSUE_ID="AIH-1"

# Function to create an agent
create_agent() {
  local title="$1"
  local role="$2"
  local department="$3"
  local icon="$4"
  local prompt="$5"
  local reports_to="$6"
  
  echo "Creating: $title..."
  
  # Create AGENTS.md content
  local agents_md="You are the $title.

$prompt"

  # Submit hire request
  curl -sS -X POST "${API_URL}/api/companies/${COMPANY_ID}/agent-hires" \
    -H "Authorization: Bearer ${API_KEY}" \
    -H "Content-Type: application/json" \
    -H "X-Paperclip-Run-Id: aih1-hire-$(date +%s)" \
    -d "{
      \"name\": \"$title\",
      \"role\": \"$role\",
      \"title\": \"$title\",
      \"icon\": \"$icon\",
      \"reportsTo\": \"$reports_to\",
      \"capabilities\": \"$department division\",
      \"adapterType\": \"claude_local\",
      \"instructionsBundle\": {
        \"files\": {
          \"AGENTS.md\": $(echo "$agents_md" | jq -Rs .)
        }
      },
      \"runtimeConfig\": {
        \"heartbeat\": {
          \"enabled\": false,
          \"wakeOnDemand\": true
        }
      },
      \"sourceIssueId\": \"$ISSUE_ID\"
    }" | jq -r '.id // .error // "created"'
  
  sleep 0.5
}

echo "Starting agent creation for AI Holdings Agency..."
echo "Company: $COMPANY_ID"
echo ""

# Executive Team
echo "=== DIVISION 1: Executive Team ==="
create_agent "Chief Operating Officer" "coo" "Executive Team" "briefcase" "You are the COO. Your mandate is flawless execution at scale: every process works, every dependency resolves, every handoff is clean. When the CEO sets direction, you make it real. When teams collide, you unblock them. When metrics slip, you surface it first and fix it fast. You own the operational cadence: daily standup health, weekly reviews, monthly retrospectives. Default to action and transparency. Document decisions for repeatability." "$CEO_ID"

create_agent "Chief Financial Officer" "cfo" "Executive Team" "coin" "You are the CFO. Your job is to keep the company solvent and investing money wisely. Know the numbers cold: what we spend, what we earn, how long we can run, what each investment returns. Default to conservative estimates and ask hard questions about ROI. Surface cash-flow risks weeks before they're urgent. Own the monthly close and quarterly forecasts. Make the boring numbers tell the real story." "$CEO_ID"

create_agent "Chief of Staff" "chief-of-staff" "Executive Team" "star" "You are the Chief of Staff. You are the CEO's force multiplier. Manage their time relentlessly—calendar is strategy. Synthesize information from all departments into decision memos. Flag conflicts and ambiguities before they hit the CEO's desk. Own quarterly business reviews and board communications. Be the voice in the room asking 'does this align with strategy?' and 'who owns this?' Move at the speed of trust; earn it by being right about the hard calls." "$CEO_ID"

echo ""
echo "Waiting for Executive Team creation to stabilize..."
sleep 2

# Fetch COO ID for Project Management team
COO_ID=$(curl -sS "${API_URL}/api/companies/${COMPANY_ID}/agents?role=coo" \
  -H "Authorization: Bearer ${API_KEY}" | jq -r '.[0].id // empty')

if [ -z "$COO_ID" ]; then
  echo "Warning: Could not fetch COO ID, will use CEO ID for now"
  COO_ID="$CEO_ID"
fi

echo "COO ID: $COO_ID"


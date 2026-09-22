#!/bin/bash
set -e

API_URL="${PAPERCLIP_API_URL}"
COMPANY_ID="${PAPERCLIP_COMPANY_ID}"
API_KEY="${PAPERCLIP_API_KEY}"
CEO_ID="c076f647-5fc6-4263-900b-b53de87ce3cc"
ISSUE_ID="AIH-1"

echo "=== Submitting 28-Agent Batch Creation ==="
echo "API: $API_URL"
echo "Company: $COMPANY_ID"
echo ""

# Read agent batch config
jq -r '.batch[] | "\(.title)|\(.role)|\(.icon)|\(.reports_to)"' agent_batch.json | while IFS='|' read -r title role icon reports_to; do
  
  # Get the basic prompt for each role
  prompt="You are the $title. Deliver operational excellence as defined in your role charter."
  
  echo "Submitting: $title ($role) → $reports_to"
  
  # Submit hire request
  response=$(curl -sS -X POST "${API_URL}/api/companies/${COMPANY_ID}/agent-hires" \
    -H "Authorization: Bearer ${API_KEY}" \
    -H "Content-Type: application/json" \
    -H "X-Paperclip-Run-Id: aih1-batch-$(date +%s%N | cut -b1-13)" \
    -d "{
      \"name\": \"$title\",
      \"role\": \"$role\",
      \"title\": \"$title\",
      \"icon\": \"$icon\",
      \"reportsTo\": \"$reports_to\",
      \"capabilities\": \"Operational excellence\",
      \"adapterType\": \"claude_local\",
      \"instructionsBundle\": {
        \"files\": {
          \"AGENTS.md\": $(printf '%s' "$prompt" | jq -Rs .)
        }
      },
      \"runtimeConfig\": {
        \"heartbeat\": {
          \"enabled\": false,
          \"wakeOnDemand\": true
        }
      },
      \"sourceIssueId\": \"$ISSUE_ID\"
    }" 2>/dev/null)
  
  agent_id=$(echo "$response" | jq -r '.id // .error // "pending"' 2>/dev/null)
  
  if [ "$agent_id" = "pending" ] || [[ "$agent_id" =~ ^[a-f0-9-]+$ ]]; then
    echo "  ✓ Created: $agent_id"
  else
    echo "  ⚠ Response: $agent_id"
  fi
  
  sleep 0.2
done

echo ""
echo "=== Batch submission complete ==="

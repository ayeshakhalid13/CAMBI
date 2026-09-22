#!/bin/bash
set -e

API_URL="${PAPERCLIP_API_URL}"
COMPANY_ID="${PAPERCLIP_COMPANY_ID}"
API_KEY="${PAPERCLIP_API_KEY}"
CEO_ID="c076f647-5fc6-4263-900b-b53de87ce3cc"
ISSUE_UUID="8c514609-08d9-495b-920a-b0af3eda437b"

# Map agent titles to valid enum roles and icons
declare -A agent_roles agent_icons agent_reports_to

# Create agents with valid enum values
agents=(
  # Executive Team → ceo role
  "Chief Operating Officer:ceo:star:${CEO_ID}"
  "Chief Financial Officer:cfo:gem:${CEO_ID}"
  "Chief of Staff:ceo:crown:${CEO_ID}"
  # Project Management → pm role
  "Program Manager:pm:target:${CEO_ID}"
  "Delivery Manager:pm:rocket:${CEO_ID}"
  "Risk Auditor:security:shield:${CEO_ID}"
  # Enterprise Software → engineer role
  "Solutions Architect:engineer:lightbulb:${CEO_ID}"
  "Technical Lead:engineer:code:${CEO_ID}"
  "Backend Engineer:engineer:database:${CEO_ID}"
  "Frontend Engineer:engineer:code:${CEO_ID}"
  "DevOps Engineer:devops:cog:${CEO_ID}"
  "QA Engineer:qa:bug:${CEO_ID}"
  # AI & Agentic Systems → researcher role
  "AI Architect:researcher:brain:${CEO_ID}"
  "Prompt Engineer:engineer:wand:${CEO_ID}"
  "Evaluation Engineer:researcher:telescope:${CEO_ID}"
  "Safety Auditor:security:lock:${CEO_ID}"
  # Business Development → general role
  "Market Research Analyst:researcher:search:${CEO_ID}"
  "Proposal Writer:designer:file-code:${CEO_ID}"
  "Sales Strategist:general:target:${CEO_ID}"
  # Content & Presentation → designer role
  "Presentation Specialist:designer:sparkles:${CEO_ID}"
  "Technical Writer:designer:file-code:${CEO_ID}"
  "Documentation Manager:general:package:${CEO_ID}"
  # Research → researcher role
  "Research Director:researcher:microscope:${CEO_ID}"
  "Technical Researcher:researcher:flask:${CEO_ID}"
  "Business Researcher:researcher:telescope:${CEO_ID}"
  # Personal Productivity → general role
  "Executive Assistant:general:mail:${CEO_ID}"
  "Calendar Manager:general:cog:${CEO_ID}"
  "Knowledge Manager:general:hexagon:${CEO_ID}"
)

echo "=== Creating 28 agents with corrected API format ==="
created=0
failed=0

for agent_spec in "${agents[@]}"; do
  IFS=':' read -r title role icon reports_to <<< "$agent_spec"
  
  echo -n "Creating: $title ($role)... "
  
  response=$(curl -sS -X POST "${API_URL}/api/companies/${COMPANY_ID}/agent-hires" \
    -H "Authorization: Bearer ${API_KEY}" \
    -H "Content-Type: application/json" \
    -d "{
      \"name\": \"$title\",
      \"role\": \"$role\",
      \"title\": \"$title\",
      \"icon\": \"$icon\",
      \"reportsTo\": \"$reports_to\",
      \"capabilities\": \"Operational agent\",
      \"adapterType\": \"claude_local\",
      \"instructionsBundle\": {
        \"files\": {
          \"AGENTS.md\": \"You are the $title. Deliver excellence in your operational domain.\"
        }
      },
      \"runtimeConfig\": {
        \"heartbeat\": {
          \"enabled\": false
        }
      },
      \"sourceIssueId\": \"$ISSUE_UUID\"
    }")
  
  if echo "$response" | jq -e '.id' > /dev/null 2>&1; then
    agent_id=$(echo "$response" | jq -r '.id')
    echo "✓ $agent_id"
    ((created++))
  else
    error=$(echo "$response" | jq -r '.error // "unknown error"')
    echo "✗ $error"
    ((failed++))
  fi
  
  sleep 0.2
done

echo ""
echo "=== Batch creation complete ==="
echo "Created: $created agents"
echo "Failed: $failed agents"


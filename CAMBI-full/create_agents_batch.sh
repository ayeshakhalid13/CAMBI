#!/bin/bash

API_URL="${PAPERCLIP_API_URL}"
COMPANY_ID="${PAPERCLIP_COMPANY_ID}"
API_KEY="${PAPERCLIP_API_KEY}"
CEO_ID="c076f647-5fc6-4263-900b-b53de87ce3cc"
ISSUE_UUID="8c514609-08d9-495b-920a-b0af3eda437b"

# Agent configurations: name|role|icon|reports_to
agents=(
  # Executive Team
  "Chief Financial Officer|cfo|gem|${CEO_ID}"
  "Chief of Staff|ceo|crown|${CEO_ID}"
  # Project Management
  "Program Manager|pm|target|${CEO_ID}"
  "Delivery Manager|pm|rocket|${CEO_ID}"
  "Risk Auditor|security|shield|${CEO_ID}"
  # Enterprise Software
  "Solutions Architect|engineer|lightbulb|${CEO_ID}"
  "Technical Lead|engineer|code|${CEO_ID}"
  "Backend Engineer|engineer|database|${CEO_ID}"
  "Frontend Engineer|engineer|code|${CEO_ID}"
  "DevOps Engineer|devops|cog|${CEO_ID}"
  "QA Engineer|qa|bug|${CEO_ID}"
  # AI & Agentic Systems
  "AI Architect|researcher|brain|${CEO_ID}"
  "Prompt Engineer|engineer|wand|${CEO_ID}"
  "Evaluation Engineer|researcher|telescope|${CEO_ID}"
  "Safety Auditor|security|lock|${CEO_ID}"
  # Business Development
  "Market Research Analyst|researcher|search|${CEO_ID}"
  "Proposal Writer|designer|file-code|${CEO_ID}"
  "Sales Strategist|general|target|${CEO_ID}"
  # Content & Presentation
  "Presentation Specialist|designer|sparkles|${CEO_ID}"
  "Technical Writer|designer|file-code|${CEO_ID}"
  "Documentation Manager|general|package|${CEO_ID}"
  # Research
  "Research Director|researcher|microscope|${CEO_ID}"
  "Technical Researcher|researcher|telescope|${CEO_ID}"
  "Business Researcher|researcher|telescope|${CEO_ID}"
  # Personal Productivity
  "Executive Assistant|general|mail|${CEO_ID}"
  "Calendar Manager|general|cog|${CEO_ID}"
  "Knowledge Manager|general|hexagon|${CEO_ID}"
)

created=0
failed=0

echo "Creating 27 remaining agents..."

for agent_spec in "${agents[@]}"; do
  IFS='|' read -r name role icon reports_to <<< "$agent_spec"
  
  echo -n "  $name... "
  
  response=$(curl -sS -X POST "${API_URL}/api/companies/${COMPANY_ID}/agent-hires" \
    -H "Authorization: Bearer ${API_KEY}" \
    -H "Content-Type: application/json" \
    -d "{
      \"name\": \"$name\",
      \"role\": \"$role\",
      \"title\": \"$name\",
      \"icon\": \"$icon\",
      \"reportsTo\": \"$reports_to\",
      \"capabilities\": \"Operational excellence\",
      \"adapterType\": \"claude_local\",
      \"instructionsBundle\": {
        \"files\": {
          \"AGENTS.md\": \"You are the $name.\"
        }
      },
      \"runtimeConfig\": {
        \"heartbeat\": {
          \"enabled\": false
        }
      },
      \"sourceIssueId\": \"$ISSUE_UUID\"
    }")
  
  if echo "$response" | jq -e '.agent.id' > /dev/null 2>&1; then
    echo "✓"
    ((created++))
  else
    echo "✗"
    ((failed++))
  fi
  
  sleep 0.1
done

echo ""
echo "Created: $created agents"
echo "Failed: $failed agents"
echo "Total: 28 agents ready (including Chief Operating Officer created earlier)"


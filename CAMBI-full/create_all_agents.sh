#!/bin/bash
set -e

API_URL="${PAPERCLIP_API_URL}"
COMPANY_ID="${PAPERCLIP_COMPANY_ID}"
API_KEY="${PAPERCLIP_API_KEY}"
CEO_ID="c076f647-5fc6-4263-900b-b53de87ce3cc"
ISSUE_ID="AIH-1"

# Declare arrays for agent info
declare -a TITLES
declare -a ROLES
declare -a ICONS
declare -a PROMPTS
declare -a REPORTS_TO

# Agent data: title|role|icon|prompt_file_marker
AGENTS=(
  # Executive Team (reports to CEO)
  "Chief Operating Officer|coo|briefcase|1.1"
  "Chief Financial Officer|cfo|coin|1.2"
  "Chief of Staff|chief-of-staff|star|1.3"
  # Project Management (reports to COO - will be updated after COO created)
  "Program Manager|program-manager|chart|2.1"
  "Delivery Manager|delivery-manager|checkmark|2.2"
  "Risk Auditor|risk-auditor|shield|2.3"
  # Enterprise Software (reports to CTO - will create CTO)
  "Solutions Architect|solutions-architect|box|3.1"
  "Technical Lead|tech-lead|code|3.2"
  "Backend Engineer|backend-engineer|database|3.3"
  "Frontend Engineer|frontend-engineer|palette|3.4"
  "DevOps Engineer|devops-engineer|server|3.5"
  "QA Engineer|qa-engineer|test-tube|3.6"
  # AI & Agentic Systems (reports to AI Director - will create AI Director)
  "AI Architect|ai-architect|lightbulb|4.1"
  "Prompt Engineer|prompt-engineer|message|4.2"
  "Evaluation Engineer|eval-engineer|graph|4.3"
  "Safety Auditor|safety-auditor|lock|4.4"
  # Business Development (reports to CRO - will create CRO)
  "Market Research Analyst|market-research|search|5.1"
  "Proposal Writer|proposal-writer|document|5.2"
  "Sales Strategist|sales-strategist|target|5.3"
  # Content & Presentation (reports to CMO - will create CMO)
  "Presentation Specialist|presentation-specialist|presentation|6.1"
  "Technical Writer|technical-writer|book|6.2"
  "Documentation Manager|docs-manager|library|6.3"
  # Research (reports to VP Research - will create VP Research)
  "Research Director|research-director|microscope|7.1"
  "Technical Researcher|tech-researcher|flask|7.2"
  "Business Researcher|business-researcher|briefcase|7.3"
  # Personal Productivity (reports to Chief of Staff)
  "Executive Assistant|exec-assistant|person|8.1"
  "Calendar Manager|calendar-manager|calendar|8.2"
  "Knowledge Manager|knowledge-manager|brain|8.3"
)

echo "=== Starting batch agent creation for AI Holdings Agency ==="
echo "Creating 28 agents across 8 divisions"
echo ""

# Function to get prompt from hiring plan
get_prompt() {
  local marker="$1"
  # Extract prompt section from ORG_HIRING_PLAN.md
  sed -n "/^### $marker /,/^### /p" ORG_HIRING_PLAN.md | grep -A 20 "Operating Prompt:" | tail -n +2 | head -n -1 | head -c 500 || echo "Operational agent for AI Holdings Agency"
}

# Create agents
for agent_spec in "${AGENTS[@]}"; do
  IFS='|' read -r title role icon marker <<< "$agent_spec"
  
  # Determine reporting line based on role
  reports_to="$CEO_ID"
  
  # For now, CEO is temporary reports-to; will be updated as managers are created
  if [[ "$marker" =~ ^2\. ]]; then
    reports_to="$CEO_ID"  # Will update to COO after COO created
  fi
  
  prompt=$(get_prompt "$marker")
  if [ -z "$prompt" ]; then
    prompt="You are the $title. Deliver excellence in your domain."
  fi
  
  echo "Creating: $title ($role)..."
  
  # Create agent via API
  response=$(curl -sS -X POST "${API_URL}/api/companies/${COMPANY_ID}/agent-hires" \
    -H "Authorization: Bearer ${API_KEY}" \
    -H "Content-Type: application/json" \
    -H "X-Paperclip-Run-Id: aih1-batch-$(date +%s)" \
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
          \"AGENTS.md\": $(echo "$prompt" | jq -Rs .)
        }
      },
      \"runtimeConfig\": {
        \"heartbeat\": {
          \"enabled\": false,
          \"wakeOnDemand\": true
        }
      },
      \"sourceIssueId\": \"$ISSUE_ID\"
    }")
  
  agent_id=$(echo "$response" | jq -r '.id // "pending"')
  echo "  → $agent_id"
  
  sleep 0.3
done

echo ""
echo "=== Agent creation batch submitted ==="
echo "Check Paperclip dashboard for agent status"


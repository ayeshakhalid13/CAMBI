"""AI analysis service using Claude API."""
import anthropic
from app.core.config import settings

client = anthropic.AsyncAnthropic(api_key=settings.CLAUDE_API_KEY)


async def analyze_pricing(competitor_data: dict, our_pricing: dict | None = None) -> dict:
    """Analyze competitor pricing and generate insights."""
    from app.services.ai.prompts import PRICING_ANALYSIS_PROMPT

    context = f"Competitor data: {competitor_data}"
    if our_pricing:
        context += f"\nOur pricing: {our_pricing}"

    response = await client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=2000,
        messages=[{"role": "user", "content": PRICING_ANALYSIS_PROMPT.format(context=context)}],
    )
    return {"analysis": response.content[0].text, "model": "claude-sonnet-4-20250514"}


async def analyze_market_position(competitors: list[dict]) -> dict:
    """Analyze market positioning across competitors."""
    from app.services.ai.prompts import MARKET_POSITION_PROMPT

    response = await client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=2000,
        messages=[{"role": "user", "content": MARKET_POSITION_PROMPT.format(competitors=str(competitors))}],
    )
    return {"analysis": response.content[0].text, "model": "claude-sonnet-4-20250514"}


async def generate_competitive_report(competitors: list[dict], report_type: str) -> dict:
    """Generate a full competitive analysis report."""
    from app.services.ai.prompts import REPORT_GENERATION_PROMPT

    response = await client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4000,
        messages=[{
            "role": "user",
            "content": REPORT_GENERATION_PROMPT.format(
                competitors=str(competitors),
                report_type=report_type
            ),
        }],
    )
    return {"report": response.content[0].text, "model": "claude-sonnet-4-20250514"}

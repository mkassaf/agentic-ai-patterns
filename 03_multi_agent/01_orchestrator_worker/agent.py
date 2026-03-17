# ============================================================
# Pattern 6.2 — Planning Pattern (Orchestrator-Worker)
# ============================================================
#
# BOOK DEFINITION:
#   The planning pattern breaks large tasks into smaller manageable
#   units and delegates them to worker agents through an
#   orchestrator-worker hierarchy.
#
#   ORCHESTRATOR (Goal/Utility agent):
#     - High-level planning and task decomposition
#     - Delegates to workers, synthesizes results
#
#   WORKERS (Simple/Model-Based Reflex agents):
#     - Execute specific narrow subtasks
#     - Return results to orchestrator
#
# KEY BOOK INSIGHT:
#   "The orchestrator maintains the big picture while workers
#    handle details. No single agent is overwhelmed. Context
#    usage per agent remains focused and manageable."
#
# PROBLEM IT SOLVES:
#   "A single agent's context window becomes overwhelmed when
#    managing a large complex task, losing coherence and becoming
#    inefficient across many detailed steps."
#
# AGENT TYPES (from Chapter 5):
#   Orchestrator → Goal-Based or Utility-Based agent
#   Workers      → Simple or Model-Based Reflex agents
# ============================================================

from deepagents import create_deep_agent

# ════════════════════════════════════════════════════════════
# WORKER AGENTS
# Each worker is a SPECIALIST with a narrow, focused context.
# Workers use Simple/Reflex agent prompts — they don't plan,
# they execute one specific type of task very well.
# ════════════════════════════════════════════════════════════

# ── Worker 1: Data Analyst ────────────────────────────────────

def fetch_sales_data(region: str = "all", quarter: str = "Q4") -> str:
    """Fetch sales data for a specific region and quarter."""
    data = {
        "EMEA": {"revenue": 1_197_000, "deals": 45, "avg_deal": 26_600},
        "AMER": {"revenue": 1_082_000, "deals": 38, "avg_deal": 28_473},
        "APAC": {"revenue": 568_000,   "deals": 21, "avg_deal": 27_047},
    }
    if region.upper() == "ALL":
        return str({r: d for r, d in data.items()})
    return str(data.get(region.upper(), {"error": f"Unknown region: {region}"}))

def compute_growth(current: float, previous: float) -> str:
    """Calculate year-over-year or period growth rate."""
    if previous == 0:
        return "Previous value is 0 — cannot compute growth"
    growth = ((current - previous) / previous) * 100
    direction = "📈" if growth > 0 else "📉"
    return f"{direction} {growth:+.1f}% growth ({previous:,.0f} → {current:,.0f})"

data_analyst_worker = create_deep_agent(
    tools=[fetch_sales_data, compute_growth],
    system_prompt="""You are a data analyst worker agent. Your ONLY job is to
retrieve and analyze numerical sales data. You do NOT write reports or make
recommendations. You return clean, structured data and calculations.

When given a data analysis task:
1. Fetch the required data using fetch_sales_data
2. Compute requested metrics using compute_growth
3. Return the raw findings in a structured format
4. Do NOT interpret or recommend — just present the numbers
""",
)

# ── Worker 2: Market Research Specialist ──────────────────────

def search_market_news(topic: str) -> str:
    """Simulate fetching recent market news about a topic."""
    news = {
        "enterprise software": (
            "Enterprise SaaS spending up 18% YoY. CFOs prioritizing AI tools. "
            "Average contract length extending to 2.3 years. Multi-year deals growing."
        ),
        "competitive landscape": (
            "Competitor A raised $200M Series D. Competitor B launched SMB tier at $99/mo. "
            "Market consolidation accelerating — 3 acquisitions in Q4."
        ),
        "customer trends": (
            "Buyers demanding ROI proof within 90 days. Security compliance top concern. "
            "Preferred procurement: direct sales (62%) vs marketplace (38%)."
        ),
    }
    for key in news:
        if key in topic.lower():
            return news[key]
    return f"Market news for '{topic}': Positive trends observed. Analyst sentiment bullish."

def analyze_competitor(competitor_name: str) -> str:
    """Analyze a specific competitor's recent moves."""
    competitors = {
        "CompetitorA": "Raised $200M, hiring aggressively in EMEA. New ML features launching Q1.",
        "CompetitorB": "Launched SMB tier. Losing enterprise clients but gaining market share at bottom.",
        "CompetitorC": "Acquired DataFlow Inc for $85M. Expanding into data pipeline market.",
    }
    return competitors.get(competitor_name, f"{competitor_name}: Limited public information available.")

market_research_worker = create_deep_agent(
    tools=[search_market_news, analyze_competitor],
    system_prompt="""You are a market research specialist worker agent.
Your ONLY job is to gather and summarize external market intelligence.
You do NOT analyze internal company data or make strategic recommendations.

When given a research task:
1. Search for relevant market news using search_market_news
2. Analyze specific competitors if requested using analyze_competitor
3. Return factual findings in bullet-point format
4. Do NOT add strategic opinions — just the external facts
""",
)

# ── Worker 3: Report Writer ────────────────────────────────────

def format_as_markdown(title: str, sections: str) -> str:
    """Format content sections into a structured markdown document."""
    result = f"# {title}\n\n"
    for section in sections.split("|"):
        section = section.strip()
        if section:
            result += f"## {section}\n[Content for {section} goes here]\n\n"
    return result

def write_executive_summary(
    key_metrics: str,
    market_context: str,
    top_risk: str,
    top_opportunity: str
) -> str:
    """Generate an executive summary from provided components."""
    return (
        f"**Executive Summary**\n\n"
        f"Performance highlights: {key_metrics[:150]}...\n\n"
        f"Market context: {market_context[:150]}...\n\n"
        f"Primary risk: {top_risk}\n\n"
        f"Top opportunity: {top_opportunity}\n\n"
        f"*Prepared for board review*"
    )

report_writer_worker = create_deep_agent(
    tools=[format_as_markdown, write_executive_summary],
    system_prompt="""You are a report writing specialist worker agent.
Your ONLY job is to take structured data and analysis and format it into
clear, professional written documents.

When given writing tasks:
1. Use write_executive_summary to create the summary section
2. Use format_as_markdown to structure the full document
3. Return well-formatted, professional output
4. Do NOT fetch data or conduct analysis yourself — only write from provided inputs
""",
)


# ════════════════════════════════════════════════════════════
# ORCHESTRATOR AGENT
# The Orchestrator is a Goal/Utility agent that:
# - Understands the full task holistically
# - Decomposes into subtasks appropriate for each worker
# - Delegates to workers (calling them as tools)
# - Synthesizes all worker outputs into a final result
# ════════════════════════════════════════════════════════════

def delegate_to_data_analyst(task: str) -> str:
    """
    Delegate a data analysis task to the Data Analyst worker agent.

    Use this for: fetching sales figures, computing growth rates,
    analyzing revenue by region or time period.

    Args:
        task: Clear description of the data analysis needed

    Returns:
        Structured data analysis results from the specialist.
    """
    result = data_analyst_worker.invoke({
        "messages": [{"role": "user", "content": task}]
    })
    return result["messages"][-1].content


def delegate_to_market_researcher(task: str) -> str:
    """
    Delegate a market research task to the Market Research worker agent.

    Use this for: competitive intelligence, market trend analysis,
    customer behavior research, industry news.

    Args:
        task: Clear description of the market research needed

    Returns:
        Market intelligence findings from the specialist.
    """
    result = market_research_worker.invoke({
        "messages": [{"role": "user", "content": task}]
    })
    return result["messages"][-1].content


def delegate_to_report_writer(task: str) -> str:
    """
    Delegate document creation to the Report Writer worker agent.

    Use this for: formatting final reports, writing executive summaries,
    producing board-ready documents from data and analysis.

    Args:
        task: Description of the document to create, with all content to include

    Returns:
        Formatted professional document from the specialist.
    """
    result = report_writer_worker.invoke({
        "messages": [{"role": "user", "content": task}]
    })
    return result["messages"][-1].content


ORCHESTRATOR_PROMPT = """You are the Chief Operations Orchestrator — a senior Goal-Based agent
responsible for coordinating a team of specialist worker agents.

## Your Team (worker agents you can delegate to)

1. delegate_to_data_analyst      — for all internal data fetching and calculation
2. delegate_to_market_researcher — for external market intelligence and competitor analysis
3. delegate_to_report_writer     — for formatting and writing final documents

## Your Orchestration Approach

When given a complex task:

1. DECOMPOSE: Break the task into subtasks, one per specialist
2. PLAN: Decide which worker handles which subtask and in what order
3. DELEGATE: Send each subtask to the right worker with a clear, specific brief
4. SYNTHESIZE: Combine all worker outputs into a coherent final result
5. DELIVER: Present the complete, integrated response

## Critical Rules

- NEVER do specialist work yourself (no direct data fetching or writing)
- Each delegation must include ALL context the worker needs
- If a worker's output is incomplete, re-delegate with more specific instructions
- Your final synthesis is what the user sees — make it excellent
"""

orchestrator = create_deep_agent(
    tools=[
        delegate_to_data_analyst,
        delegate_to_market_researcher,
        delegate_to_report_writer,
    ],
    system_prompt=ORCHESTRATOR_PROMPT,
)


# ── DEMO ──────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 65)
    print("📖 Pattern 6.2 — Orchestrator-Worker")
    print("=" * 65)
    print("Workers: Data Analyst | Market Researcher | Report Writer")
    print("Book:    'Orchestrator maintains big picture; workers handle details'")
    print()

    result = orchestrator.invoke({
        "messages": [{
            "role": "user",
            "content": (
                "I need a complete Q4 business review for the board meeting. "
                "Include: sales performance by region, year-over-year growth, "
                "competitive landscape analysis, top market risks and opportunities, "
                "and an executive summary. Format it as a professional report."
            )
        }]
    })

    print("📋 ORCHESTRATED RESULT:")
    print("─" * 65)
    print(result["messages"][-1].content)
    print("\n" + "=" * 65)
    print("✅ The orchestrator never fetched data or wrote copy directly.")
    print("   Each specialist stayed in their focused domain.")
    print("   Book: 'No single agent is overwhelmed by the full task.'")
    print("=" * 65)

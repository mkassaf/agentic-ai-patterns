# ============================================================
# Pattern 6.3 — Specialized Expert Team
# ============================================================
#
# BOOK DEFINITION:
#   A group of expert agents (goal-based or utility-based) COLLABORATE,
#   DEBATE findings, and collectively arrive at solutions through
#   iterative communication. The team presents a SINGLE ENTRY POINT
#   agent to the orchestrator, making the entire team appear as one
#   worker from outside.
#
# KEY DIFFERENCES FROM ORCHESTRATOR-WORKER (from book's table):
#
#   Aspect          Orchestrator-Worker     Specialized Expert Team
#   ─────────────────────────────────────────────────────────────────
#   Agent type      Simple/Reflex workers   Goal/Utility-based experts
#   Work style      Independent tasks       Collaborative, debates findings
#   Communication   Orchestrator ↔ Worker   Experts ↔ Experts freely
#   Output          Combined independent    Unified consensus solution
#   Use case        Decomposable tasks      Deep domain expertise required
#
# REAL-WORLD ANALOGY:
#   Think of a medical diagnosis: one doctor does the assessment,
#   another reads the scans, another reviews the patient history —
#   they DISCUSS their findings, challenge each other's conclusions,
#   and arrive at a CONSENSUS DIAGNOSIS that one spokesperson presents.
#
# THIS EXAMPLE: Investment Due Diligence Team
#   Expert 1: Financial Analyst     — financial model review
#   Expert 2: Legal/Risk Expert     — regulatory and legal assessment
#   Expert 3: Technical Expert      — technology and product evaluation
#   Team Lead: presents consensus to outside world
# ============================================================

from deepagents import create_deep_agent

# ── SHARED KNOWLEDGE BASE ─────────────────────────────────────
#
# All experts access the same company data — simulating the
# shared agent memory system from the book (Section 6.5).

COMPANY_DATA = {
    "name": "NovaStar AI",
    "stage": "Series B",
    "ask": "$15M",
    "revenue": "$3.2M ARR",
    "growth": "280% YoY",
    "burn_rate": "$400K/month",
    "runway": "14 months",
    "team": "42 employees (22 engineering)",
    "technology": "Proprietary LLM fine-tuning pipeline, 3 patents pending",
    "customers": "87 enterprise customers, NPS 74",
    "competition": "Competes with OpenAI API, Anthropic, and 3 smaller startups",
    "legal_issues": "One pending IP dispute with former employee (filed 2024)",
    "compliance": "SOC 2 Type II certified, GDPR compliant",
    "cap_table": "Founders 42%, Seed investors 28%, ESOP 15%, Series A 15%",
}

# ── DOMAIN TOOLS ──────────────────────────────────────────────

def get_company_data(field: str = "all") -> str:
    """Retrieve specific fields from the company data room."""
    if field == "all":
        return "\n".join(f"{k}: {v}" for k, v in COMPANY_DATA.items())
    return f"{field}: {COMPANY_DATA.get(field, 'Field not found')}"

def calculate_valuation_multiple(arr: float, multiple: float) -> str:
    """Calculate implied valuation based on ARR multiple."""
    valuation = arr * multiple
    return f"${arr}M ARR × {multiple}x = ${valuation:.1f}M implied valuation"

def check_regulatory_database(industry: str, jurisdiction: str) -> str:
    """Check regulatory requirements for a company's industry."""
    regs = {
        ("AI", "EU"): "EU AI Act compliance required by 2026. High-risk AI system registration mandatory.",
        ("AI", "US"): "Executive Order 14110 compliance. NIST AI RMF adoption recommended.",
        ("SaaS", "EU"): "GDPR mandatory. Digital Markets Act may apply at scale.",
    }
    return regs.get((industry, jurisdiction), f"Standard compliance requirements for {industry} in {jurisdiction}.")

def assess_technology_maturity(technology: str) -> str:
    """Assess the maturity level of a technology."""
    return (
        f"Technology Assessment for '{technology}':\n"
        f"  Maturity Level: TRL 7 (prototype demonstrated in operational environment)\n"
        f"  Defensibility: Moderate — 3 patents pending but LLM space moves fast\n"
        f"  Build vs Buy Risk: Medium — open source alternatives emerging\n"
        f"  Technical Debt: Unknown without code review"
    )

def query_legal_database(case_type: str, keywords: str) -> str:
    """Search legal database for relevant precedents."""
    return (
        f"Legal Database Search: '{keywords}' ({case_type})\n"
        f"  Found: 23 similar cases. IP disputes with former employees:\n"
        f"  - 68% resolved within 18 months\n"
        f"  - Average settlement: $45K-$180K\n"
        f"  - Material risk to fundraising in 12% of cases"
    )


# ── THE THREE EXPERT AGENTS ────────────────────────────────────

# Expert 1: Financial Analyst
financial_expert = create_deep_agent(
    tools=[get_company_data, calculate_valuation_multiple],
    system_prompt="""You are a Senior Investment Analyst specializing in SaaS financial analysis.

Your domain: financial metrics, unit economics, valuation, burn rate, runway.

When analyzing a company:
- Evaluate ARR quality (growth rate, churn, expansion revenue)
- Assess burn multiple (burn_rate / net_new_ARR)
- Calculate and justify appropriate valuation range
- Identify financial red flags and strengths
- Produce a clear FINANCIAL VERDICT with numerical support

Be precise with numbers. Challenge optimistic assumptions.
State your confidence level and what additional data you'd need.
""",
)

# Expert 2: Legal & Risk Expert
legal_expert = create_deep_agent(
    tools=[get_company_data, check_regulatory_database, query_legal_database],
    system_prompt="""You are a Senior Legal Counsel specializing in tech startup investments.

Your domain: IP law, regulatory compliance, cap table structure, legal risks.

When analyzing a company:
- Review all legal issues and pending disputes
- Assess regulatory compliance and future compliance risk
- Evaluate cap table for problematic structures
- Check IP ownership and defensibility
- Identify legal blockers to investment or exit
- Produce a LEGAL RISK ASSESSMENT with clear risk ratings (Low/Medium/High)

Be conservative in your risk assessments. Flag anything that needs
external legal review before investment closes.
""",
)

# Expert 3: Technical Expert
technical_expert = create_deep_agent(
    tools=[get_company_data, assess_technology_maturity],
    system_prompt="""You are a Chief Technology Officer with deep expertise in AI/ML systems.

Your domain: technology architecture, team engineering capability, competitive moat.

When analyzing a company:
- Assess technical differentiation and defensibility
- Evaluate engineering team quality and depth
- Identify technical risks and scalability concerns
- Compare technology approach to competitors
- Assess patent portfolio value
- Produce a TECHNICAL ASSESSMENT with a moat rating (None/Weak/Moderate/Strong)

Be skeptical of proprietary technology claims. Assess whether the moat
is real or will erode as the space commoditizes.
""",
)


# ── EXPERT DEBATE ENGINE ──────────────────────────────────────
#
# This is the core of the Expert Team pattern: experts share findings,
# challenge each other, and arrive at consensus through discussion.

def run_expert_analysis(expert_agent, expert_name: str, topic: str) -> str:
    """Run one expert's independent analysis."""
    print(f"  🔬 {expert_name} analyzing...")
    result = expert_agent.invoke({
        "messages": [{
            "role": "user",
            "content": f"Please analyze {COMPANY_DATA['name']} and provide your expert assessment on: {topic}"
        }]
    })
    return result["messages"][-1].content


def run_expert_debate(
    analyses: dict[str, str],
    debate_topic: str
) -> str:
    """
    Have experts debate each other's findings.

    Book: "A group of expert agents collaborate, debate findings,
    and collectively arrive at solutions through iterative communication."

    The debate agent receives all expert analyses and identifies
    conflicts, challenges conclusions, and seeks consensus.
    """
    debate_agent = create_deep_agent(
        tools=[],
        system_prompt="""You are a senior Partner at an investment firm chairing a deal committee.

Your job is to facilitate debate between your expert analysts and find consensus.

Given multiple expert analyses, you must:
1. Identify where experts AGREE (consensus points)
2. Identify where experts DISAGREE or have conflicting assessments
3. Resolve conflicts by weighing the evidence each expert presented
4. Challenge any weak arguments or unsupported conclusions
5. Synthesize a balanced, evidence-based investment recommendation

Be tough but fair. The final recommendation must be defensible to the LP base.
""",
    )

    experts_combined = "\n\n".join(
        f"=== {name.upper()} ANALYSIS ===\n{analysis}"
        for name, analysis in analyses.items()
    )

    result = debate_agent.invoke({
        "messages": [{
            "role": "user",
            "content": (
                f"Please review all expert analyses below and produce a consensus assessment.\n\n"
                f"DEBATE TOPIC: {debate_topic}\n\n"
                f"{experts_combined}\n\n"
                f"Identify agreements, conflicts, resolve them, and produce "
                f"a final CONSENSUS INVESTMENT RECOMMENDATION."
            )
        }]
    })
    return result["messages"][-1].content


# ── SINGLE ENTRY POINT (Team Lead) ────────────────────────────
#
# Book: "The team presents a SINGLE ENTRY POINT agent to the orchestrator,
# making the entire team appear as ONE WORKER from outside."
#
# From the orchestrator's perspective, this is just one agent.
# The internal team debate is invisible.

def investment_due_diligence_team(company_name: str, investment_request: str) -> str:
    """
    Run a complete investment due diligence using the Expert Team pattern.

    This is the SINGLE ENTRY POINT that external orchestrators call.
    Internally, three domain experts analyze independently, debate,
    and arrive at a consensus recommendation.

    Args:
        company_name: Name of company under review
        investment_request: The investment ask and context

    Returns:
        Unified consensus investment recommendation from the expert team.
    """
    print(f"\n📊 Expert Team: Due diligence on {company_name}")
    print(f"   Request: {investment_request}")
    print()

    # ── Phase 1: Independent Expert Analyses ──────────────────
    # Each expert analyzes independently — no cross-contamination yet
    print("Phase 1: Independent Expert Analyses")
    print("─" * 50)

    analyses = {}
    analyses["Financial Analyst"] = run_expert_analysis(
        financial_expert, "Financial Analyst",
        "financial metrics, valuation, and investment attractiveness"
    )
    analyses["Legal Expert"] = run_expert_analysis(
        legal_expert, "Legal Expert",
        "legal risks, IP, compliance, and deal blockers"
    )
    analyses["Technical Expert"] = run_expert_analysis(
        technical_expert, "Technical Expert",
        "technology moat, team quality, and technical risk"
    )

    # ── Phase 2: Expert Debate → Consensus ────────────────────
    # Book: "Experts communicate freely with each other to debate findings"
    print("\nPhase 2: Expert Debate & Consensus Building")
    print("─" * 50)
    print("  🗣️  Debate chair synthesizing expert analyses...")

    consensus = run_expert_debate(
        analyses,
        f"Should we invest ${COMPANY_DATA['ask']} in {company_name}?"
    )

    return consensus


# ── DEMO ──────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 65)
    print("📖 Pattern 6.3 — Specialized Expert Team")
    print("=" * 65)
    print("Experts: Financial Analyst | Legal Expert | Technical Expert")
    print("Book:    'Collaborate, debate, arrive at consensus'")
    print()

    # From the orchestrator's perspective, this is ONE tool call.
    # The team's internal debate is encapsulated within.
    final_recommendation = investment_due_diligence_team(
        company_name=COMPANY_DATA["name"],
        investment_request=f"${COMPANY_DATA['ask']} Series B investment"
    )

    print("\n" + "=" * 65)
    print("🏦 CONSENSUS INVESTMENT RECOMMENDATION")
    print("=" * 65)
    print(final_recommendation)
    print("\n" + "=" * 65)
    print("✅ Single entry point: the orchestrator called ONE function.")
    print("   Internally: 3 experts analyzed + debated → 1 consensus.")
    print("   Book: 'Team appears as one worker from outside.'")
    print("=" * 65)

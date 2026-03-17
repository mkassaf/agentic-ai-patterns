# ============================================================
# Pattern 8.1 — Plan-and-Execute
# ============================================================
#
# BOOK DEFINITION:
#   Separate planning from execution into two distinct phases.
#   In the planning phase, the LLM generates a COMPLETE step-by-step
#   plan before any action is taken. In the execution phase, the
#   controller executes each step WITHOUT calling the LLM again.
#
# TWO PHASES (from book):
#
#   PLANNING PHASE:
#     LLM receives the full task description
#     LLM produces a complete plan from beginning to end
#     LLM considers the ENTIRE task holistically (not just next step)
#     Plan is handed to the controller — LLM's work is done
#
#   EXECUTION PHASE:
#     Controller reads the plan and executes each step sequentially
#     NO LLM calls during normal execution
#     If a step FAILS unexpectedly → controller triggers REPLANNING
#     Replanning calls LLM once more to revise from the failure point
#
# KEY COMPARISON (from book):
#
#   Metric        Plan-and-Execute    ReAct
#   ──────────────────────────────────────────
#   LLM calls     1-2 total           After EVERY action
#   Cost          Low                 High
#   Latency       Low                 High
#   Adaptability  Low                 High
#   Best for      Predictable tasks   Uncertain tasks
# ============================================================

import time
from typing import Optional
from deepagents import create_deep_agent

# ── EXECUTION TOOLS ───────────────────────────────────────────
#
# These tools represent the real-world actions the controller
# executes during the Execution Phase — WITHOUT calling the LLM.

def fetch_data(source: str, parameters: str = "") -> str:
    """
    Retrieve data from a specified source system.

    Args:
        source: Data source name (e.g., "sales_db", "crm_api", "analytics")
        parameters: Query parameters or filters

    Returns:
        Retrieved data as a formatted string.
    """
    # Simulate different data sources
    mock_data = {
        "sales_db": (
            "Q4 Sales Data:\n"
            "  Revenue: $2,847,300\n"
            "  Units sold: 14,238\n"
            "  Top product: Enterprise License ($1.2M)\n"
            "  Regions: EMEA 42%, AMER 38%, APAC 20%"
        ),
        "crm_api": (
            "Customer Data:\n"
            "  Total accounts: 847\n"
            "  New accounts Q4: 63\n"
            "  Churned accounts: 12\n"
            "  NPS score: 71\n"
            "  Support tickets: 234 (avg resolution 4.2h)"
        ),
        "analytics": (
            "Product Analytics:\n"
            "  MAU: 12,450\n"
            "  DAU/MAU ratio: 0.34\n"
            "  Avg session: 18.3 min\n"
            "  Feature adoption: API 67%, Dashboard 89%, Reports 45%"
        ),
        "hr_system": (
            "HR Data:\n"
            "  Headcount: 156\n"
            "  New hires Q4: 18\n"
            "  Attrition rate: 8.2%\n"
            "  Eng/Sales/Other: 68/42/46"
        ),
    }
    data = mock_data.get(source.lower(), f"[Data from {source}: {parameters}]")
    print(f"   🗄️  fetch_data({source}) → {len(data)} chars")
    return data


def analyze_data(data: str, analysis_type: str) -> str:
    """
    Perform a specific type of analysis on provided data.

    Args:
        data: The data to analyze (from fetch_data)
        analysis_type: Type of analysis (trend, comparison, summary, risk)

    Returns:
        Analysis results as formatted text.
    """
    print(f"   📊 analyze_data(type={analysis_type}) → running...")
    time.sleep(0.1)  # Simulate processing

    analyses = {
        "trend":
            "Trend Analysis: Revenue grew 23% YoY. Enterprise segment outpacing SMB 3:1. "
            "APAC showing highest growth rate at 47% but smallest base.",
        "comparison":
            "Comparison: Q4 vs Q3: Revenue +12%, New accounts +8%, Churn -3%. "
            "Q4 significantly stronger across all metrics.",
        "summary":
            "Executive Summary: Strong Q4 performance. Revenue and customer metrics "
            "trending positively. Product engagement healthy. Retention improving.",
        "risk":
            "Risk Assessment: EMEA concentration (42%) creates geographic risk. "
            "Support ticket volume up 18% — may signal product complexity issues. "
            "NPS of 71 is strong but monitoring recommended.",
    }
    return analyses.get(analysis_type.lower(), f"Analysis ({analysis_type}) complete on provided data.")


def generate_report(
    title: str,
    sections: str,
    format_type: str = "markdown"
) -> str:
    """
    Generate a formatted report from analyzed data.

    Args:
        title: Report title
        sections: Comma-separated list of sections to include
        format_type: Output format (markdown, html, plain)

    Returns:
        Formatted report string.
    """
    print(f"   📄 generate_report('{title}') → formatting {format_type}...")
    section_list = [s.strip() for s in sections.split(",")]
    report = f"# {title}\n\n"
    for section in section_list:
        report += f"## {section}\n[{section} content generated from analyzed data]\n\n"
    report += "_Generated by Plan-and-Execute Agent_"
    return report


def send_notification(recipient: str, subject: str, body: str) -> str:
    """
    Send a notification or email to a recipient.

    Args:
        recipient: Email or team name
        subject: Message subject
        body: Message body

    Returns:
        Confirmation string.
    """
    print(f"   📧 send_notification(to={recipient}) → sent")
    return f"✅ Notification sent to {recipient}: '{subject}'"


def save_file(filename: str, content: str) -> str:
    """
    Save content to a file.

    Args:
        filename: Output filename
        content: File content to save

    Returns:
        Confirmation with file path.
    """
    import os
    os.makedirs("output", exist_ok=True)
    filepath = f"output/{filename}"
    with open(filepath, "w") as f:
        f.write(content)
    print(f"   💾 save_file({filename}) → saved")
    return f"✅ Saved to {filepath}"


# ── PHASE 1: PLANNER AGENT ────────────────────────────────────
#
# The Planner sees the ENTIRE task and produces a COMPLETE plan
# before any execution begins. This is the key distinction from ReAct
# where the LLM plans one step at a time.

PLANNER_PROMPT = """You are a strategic task planner using the Plan-and-Execute pattern.

## Your Role

You receive a task description and must produce a COMPLETE, DETAILED execution plan
before any actions are taken. Think holistically about the entire task.

## Plan Format

Output ONLY a numbered plan in this exact format:

EXECUTION PLAN:
STEP 1: [tool_name] | [parameters] | [what this step achieves]
STEP 2: [tool_name] | [parameters] | [what this step achieves]
STEP 3: [tool_name] | [parameters] | [what this step achieves]
...
STEP N: [tool_name] | [parameters] | [what this step achieves]

## Available Tools

- fetch_data(source, parameters)     — retrieve data from a system
- analyze_data(data, analysis_type)  — perform analysis (trend/comparison/summary/risk)
- generate_report(title, sections, format_type) — create formatted report
- send_notification(recipient, subject, body)   — send email/notification
- save_file(filename, content)       — save output to file

## Planning Rules

1. Plan ALL steps needed to complete the task from start to finish
2. Each step must depend only on data available from previous steps
3. Be specific with parameters — the executor cannot ask for clarification
4. Include the notification/save step at the end if appropriate
5. Do NOT execute anything — produce the plan ONLY
"""

planner_agent = create_deep_agent(
    tools=[],  # Planner has NO tools — it only reasons and plans
    system_prompt=PLANNER_PROMPT,
)


# ── PLAN PARSER ───────────────────────────────────────────────

def parse_plan(plan_text: str) -> list[dict]:
    """
    Parse the LLM's text plan into structured step objects.

    Book: "The controller reads the plan and executes each step."
    This is the controller's parsing logic.
    """
    steps = []
    for line in plan_text.split("\n"):
        line = line.strip()
        if line.startswith("STEP ") and "|" in line:
            # Remove "STEP N: " prefix
            content = line.split(":", 1)[1].strip() if ":" in line else line
            parts = [p.strip() for p in content.split("|")]
            if len(parts) >= 2:
                steps.append({
                    "tool": parts[0],
                    "params": parts[1] if len(parts) > 1 else "",
                    "goal": parts[2] if len(parts) > 2 else "",
                    "status": "pending",
                    "result": None,
                })
    return steps


# ── PHASE 2: EXECUTOR (the controller) ───────────────────────
#
# The executor runs each plan step WITHOUT calling the LLM.
# This is why Plan-and-Execute is much cheaper than ReAct.
# The executor carries a shared context dict so each step can
# reference results from previous steps.

TOOL_MAP = {
    "fetch_data": fetch_data,
    "analyze_data": analyze_data,
    "generate_report": generate_report,
    "send_notification": send_notification,
    "save_file": save_file,
}

def execute_plan(steps: list[dict], verbose: bool = True) -> list[dict]:
    """
    Execute a parsed plan step-by-step WITHOUT calling the LLM.

    Book: "The controller reads the plan and executes each step
    sequentially. No LLM calls during normal execution."

    Args:
        steps: Parsed plan steps from parse_plan()
        verbose: Print step progress

    Returns:
        Steps with results and statuses filled in.
    """
    # Shared context: each step can reference previous step results
    context = {}

    for i, step in enumerate(steps, 1):
        tool_name = step["tool"]
        params = step["params"]
        goal = step["goal"]

        if verbose:
            print(f"\n  Step {i}/{len(steps)}: {tool_name}")
            print(f"  Goal: {goal}")

        # Inject previous step results into parameters if referenced
        for key, value in context.items():
            if f"{{{key}}}" in params:
                params = params.replace(f"{{{key}}}", str(value)[:200])

        # Look up and call the tool
        tool_fn = TOOL_MAP.get(tool_name)
        if not tool_fn:
            step["status"] = "error"
            step["result"] = f"Unknown tool: {tool_name}"
            if verbose:
                print(f"  ❌ Unknown tool: {tool_name}")
            # Book: "If a step fails, the controller triggers replanning"
            # (replanning logic omitted for brevity — would call planner again)
            continue

        try:
            # Parse params as keyword args (simple format: "key=val, key2=val2")
            kwargs = {}
            if params and "=" in params:
                for pair in params.split(","):
                    if "=" in pair:
                        k, v = pair.strip().split("=", 1)
                        kwargs[k.strip()] = v.strip().strip("'\"")
            elif params:
                # Single positional arg
                first_param = list(tool_fn.__code__.co_varnames)[0]
                kwargs = {first_param: params}

            result = tool_fn(**kwargs) if kwargs else tool_fn(params)
            step["status"] = "success"
            step["result"] = result

            # Store result in context for later steps to reference
            context[f"step{i}_result"] = result

            if verbose:
                print(f"  ✅ Complete: {str(result)[:80]}...")

        except Exception as e:
            step["status"] = "error"
            step["result"] = str(e)
            if verbose:
                print(f"  ❌ Error: {e}")

    return steps


# ── FULL PLAN-AND-EXECUTE PIPELINE ────────────────────────────

def plan_and_execute(task: str, verbose: bool = True) -> dict:
    """
    Run the complete Plan-and-Execute pattern on a task.

    Phase 1: Call LLM ONCE to generate the full plan
    Phase 2: Execute every step WITHOUT calling LLM again

    Args:
        task: The task description
        verbose: Print progress

    Returns:
        Dict with plan_text, parsed_steps, executed_steps, llm_calls_used
    """
    print(f"\n📋 Task: {task}")
    print("─" * 60)

    # ── Phase 1: Plan (ONE LLM call) ──────────────────────────
    if verbose:
        print("\n🧠 Phase 1: Planner generating complete plan (1 LLM call)...")

    plan_result = planner_agent.invoke({
        "messages": [{"role": "user", "content": f"Create an execution plan for this task:\n\n{task}"}]
    })
    plan_text = plan_result["messages"][-1].content

    if verbose:
        print("\n📝 Generated Plan:")
        print(plan_text)

    # Parse the text plan into structured steps
    steps = parse_plan(plan_text)
    if verbose:
        print(f"\n✅ Plan parsed: {len(steps)} steps identified")

    # ── Phase 2: Execute (ZERO additional LLM calls) ──────────
    if verbose:
        print("\n⚙️  Phase 2: Executing plan (0 additional LLM calls)...")

    executed_steps = execute_plan(steps, verbose=verbose)

    # Count successes and failures
    successes = sum(1 for s in executed_steps if s["status"] == "success")
    errors = sum(1 for s in executed_steps if s["status"] == "error")

    return {
        "task": task,
        "plan_text": plan_text,
        "total_steps": len(executed_steps),
        "successes": successes,
        "errors": errors,
        "llm_calls_used": 1,  # Only the planning call!
        "steps": executed_steps,
    }


# ── DEMO ──────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 65)
    print("📖 Pattern 8.1 — Plan-and-Execute")
    print("=" * 65)
    print("Book principle: Plan EVERYTHING upfront, then execute")
    print("LLM calls:      1 (planning) vs ReAct's N (one per action)")
    print()

    # Example: Multi-step business report generation
    # This task has a predictable, linear workflow — ideal for Plan-and-Execute
    result = plan_and_execute(
        "Generate a complete Q4 business review. "
        "Fetch sales data, CRM data, and analytics data. "
        "Perform trend analysis and risk assessment. "
        "Generate a markdown report with an executive summary. "
        "Save it to a file and notify the leadership team."
    )

    print("\n" + "=" * 65)
    print("📊 EXECUTION SUMMARY")
    print("=" * 65)
    print(f"  Total steps:     {result['total_steps']}")
    print(f"  Successes:       {result['successes']}")
    print(f"  Errors:          {result['errors']}")
    print(f"  LLM calls used:  {result['llm_calls_used']} (vs ReAct's ~{result['total_steps']})")
    print(f"\n  Cost advantage:  {result['total_steps']}x fewer LLM calls than ReAct")
    print("=" * 65)

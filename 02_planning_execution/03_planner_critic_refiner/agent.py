# ============================================================
# Pattern 8.4 — Planner-Critic-Refiner
# ============================================================
#
# BOOK DEFINITION:
#   A feedback loop between a Planner, a Critic, and a Refiner —
#   all using the SAME LLM but with DIFFERENT system prompts and
#   DISTINCT evaluation criteria — iteratively improves the plan
#   before execution begins.
#
# THREE ROLES (from book):
#   PLANNER  → creates the initial plan using standard planning prompt
#   CRITIC   → evaluates the plan against specific criteria:
#               logical sequence, resource availability, constraint
#               compliance, safety, and implicit assumptions
#              → produces a verdict and explanation
#   REFINER  → the Planner assumes this role when prompted with
#               critic feedback; incorporates issues into revised plan
#
# TERMINATION (from book):
#   ✅ Quality threshold reached (critic scores ≥ defined minimum)
#   ✅ Maximum iteration count reached (use best plan produced)
#
# CRITICAL TRADE-OFFS (book's exact words):
#   "Significantly slower, more expensive, and more architecturally
#    complex than all other planning patterns. Apply ONLY when absolute
#    plan correctness is more important than speed or cost — high-stakes,
#    irreversible, or safety-critical tasks."
#
# VS REFLECTION (7.3):
#   Reflection    → improves OUTPUT quality after generation
#   PCR           → improves PLAN quality BEFORE execution starts
# ============================================================

from deepagents import create_deep_agent

# ── ROLE 1: PLANNER ───────────────────────────────────────────
#
# Produces the initial plan. Standard planning system prompt.
# Also used as the REFINER when given critic feedback.

PLANNER_SYSTEM_PROMPT = """You are a senior project planner specializing in
high-stakes operational planning.

## Planner Mode
When given a task, produce a detailed, step-by-step execution plan.

Include for each step:
- Step number and clear name
- Exact action to take
- Resources required (personnel, tools, time estimates)
- Dependencies on previous steps
- Risk factors for this step
- Verification criterion (how to know this step succeeded)

## Refiner Mode
When given a plan PLUS critic feedback, produce a revised plan that:
- Fixes EVERY issue identified by the critic
- Explicitly notes what changed and why
- Maintains all the good elements from the previous plan

Label your output clearly:
- "INITIAL PLAN:" if this is a first-pass plan
- "REVISED PLAN (iteration N):" if this incorporates critic feedback
"""

planner_agent = create_deep_agent(
    tools=[],
    system_prompt=PLANNER_SYSTEM_PROMPT,
)

# ── ROLE 2: CRITIC ────────────────────────────────────────────
#
# Evaluates the plan against strict criteria.
# Uses a DIFFERENT system prompt to adopt a critical, skeptical mindset.
# Book: "Different system prompts and distinct evaluation criteria"

CRITIC_SYSTEM_PROMPT = """You are a risk analyst and quality assurance expert.
Your job is to CRITICALLY evaluate plans — not to praise them.

## Evaluation Criteria (check ALL of these)

1. LOGICAL SEQUENCE
   - Are steps in a valid order? Can step N actually precede step N+1?
   - Are there circular dependencies?

2. RESOURCE AVAILABILITY
   - Are required resources (time, personnel, tools, access) realistic?
   - Are time estimates achievable? Is parallelism assumed but impossible?

3. CONSTRAINT COMPLIANCE
   - Does the plan violate any stated constraints?
   - Are regulatory, safety, or policy requirements respected?

4. HIDDEN ASSUMPTIONS
   - What does the plan assume without stating? List every assumption.
   - Which assumptions are questionable or likely wrong?

5. FAILURE MODES
   - What could go wrong at each step?
   - Does the plan have contingencies for likely failures?

6. COMPLETENESS
   - Are there gaps between steps where something critical is skipped?
   - Does the plan actually achieve the stated goal?

## Your Output Format

CRITIC EVALUATION:

SCORE: X/10

LOGICAL SEQUENCE: [PASS/FAIL] — [explanation]
RESOURCE AVAILABILITY: [PASS/FAIL] — [explanation]
CONSTRAINT COMPLIANCE: [PASS/FAIL] — [explanation]
HIDDEN ASSUMPTIONS: [list them all]
FAILURE MODES: [list top 3 risks]
COMPLETENESS: [PASS/FAIL] — [explanation]

CRITICAL ISSUES (must fix before execution):
- Issue 1: [description] → [specific required fix]
- Issue 2: [description] → [specific required fix]

MINOR ISSUES (should improve):
- Issue A: [description] → [suggested fix]

VERDICT: APPROVED / NEEDS REVISION
(APPROVED only if score ≥ 8 AND no CRITICAL ISSUES remain)

INSTRUCTIONS FOR REFINER:
[Specific, actionable instructions for the refiner to fix each issue]
"""

critic_agent = create_deep_agent(
    tools=[],
    system_prompt=CRITIC_SYSTEM_PROMPT,
)


# ── PLANNER-CRITIC-REFINER PIPELINE ───────────────────────────

def planner_critic_refiner(
    task: str,
    constraints: str = "",
    quality_threshold: int = 8,
    max_iterations: int = 3,
    verbose: bool = True,
) -> dict:
    """
    Run the Planner-Critic-Refiner pattern on a planning task.

    The cycle:
        Plan → Critique → [if not approved] Refine → Critique → ...
        until APPROVED verdict or max_iterations reached.

    Args:
        task: The planning task description
        constraints: Hard constraints the plan must satisfy
        quality_threshold: Minimum score (0-10) for approval
        max_iterations: Maximum plan-critique-refine cycles
        verbose: Print progress

    Returns:
        Dict with all plans, critiques, final_plan, iterations_used,
        and whether quality_threshold was achieved.
    """
    full_task = task
    if constraints:
        full_task += f"\n\nHARD CONSTRAINTS (the plan must satisfy ALL of these):\n{constraints}"

    history = {
        "task": task,
        "constraints": constraints,
        "plans": [],
        "critiques": [],
        "final_plan": None,
        "iterations_used": 0,
        "threshold_achieved": False,
    }

    current_plan = None

    for iteration in range(max_iterations):
        history["iterations_used"] = iteration + 1

        # ── Step 1: Plan (or Refine) ───────────────────────────
        if iteration == 0:
            # First pass: Planner creates initial plan
            if verbose:
                print(f"\n  📝 Iteration {iteration+1}: Planner creating initial plan...")

            plan_prompt = f"Create an initial plan for this task:\n\n{full_task}"
            label = "INITIAL PLAN:"
        else:
            # Subsequent passes: Planner acts as Refiner
            if verbose:
                print(f"\n  ✏️  Iteration {iteration+1}: Refiner improving plan based on critique...")

            last_critique = history["critiques"][-1]
            plan_prompt = (
                f"ORIGINAL TASK:\n{full_task}\n\n"
                f"PREVIOUS PLAN (to revise):\n{current_plan}\n\n"
                f"CRITIC'S FEEDBACK (fix all issues below):\n{last_critique}\n\n"
                f"Produce REVISED PLAN (iteration {iteration+1}) addressing all issues."
            )
            label = f"REVISED PLAN (iteration {iteration+1}):"

        plan_result = planner_agent.invoke({
            "messages": [{"role": "user", "content": plan_prompt}]
        })
        current_plan = plan_result["messages"][-1].content
        history["plans"].append(current_plan)

        if verbose:
            word_count = len(current_plan.split())
            print(f"     Plan produced ({word_count} words)")

        # ── Step 2: Critic evaluates the plan ──────────────────
        if verbose:
            print(f"  🔍 Iteration {iteration+1}: Critic evaluating plan...")

        critique_prompt = (
            f"TASK THAT WAS PLANNED:\n{full_task}\n\n"
            f"PLAN TO EVALUATE:\n{current_plan}"
        )
        critique_result = critic_agent.invoke({
            "messages": [{"role": "user", "content": critique_prompt}]
        })
        critique = critique_result["messages"][-1].content
        history["critiques"].append(critique)

        # Extract score from critique
        score = None
        verdict = "NEEDS REVISION"
        for line in critique.split("\n"):
            if line.strip().startswith("SCORE:"):
                try:
                    score_str = line.split(":")[1].strip().split("/")[0]
                    score = int(score_str)
                except (ValueError, IndexError):
                    pass
            if "VERDICT: APPROVED" in line.upper():
                verdict = "APPROVED"
            elif "VERDICT: NEEDS REVISION" in line.upper():
                verdict = "NEEDS REVISION"

        if verbose:
            score_display = f"{score}/10" if score is not None else "?/10"
            print(f"     Score: {score_display} | Verdict: {verdict}")

        # ── Check termination conditions ───────────────────────
        # Book: "Quality threshold reached OR maximum iteration count"
        if verdict == "APPROVED" or (score is not None and score >= quality_threshold):
            if verbose:
                print(f"\n  ✅ APPROVED after {iteration+1} iteration(s)!")
            history["threshold_achieved"] = True
            break

        if iteration == max_iterations - 1:
            if verbose:
                print(f"\n  ⚠️  Max iterations ({max_iterations}) reached. Using best plan.")
            break

    history["final_plan"] = current_plan
    return history


# ── DEMO ──────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 65)
    print("📖 Pattern 8.4 — Planner-Critic-Refiner")
    print("=" * 65)
    print("Book principle: Iterative plan quality via Planner → Critic → Refiner loop")
    print("Use case:       High-stakes tasks where correctness > speed")
    print()

    # ── Example: Critical infrastructure migration (high-stakes, irreversible)
    # Book: "Apply only when absolute plan correctness is more important than speed"
    # A database migration is the ideal example — mistakes are costly to reverse.

    task = (
        "Plan a zero-downtime migration of our production PostgreSQL database "
        "(500GB, 2M daily users) from AWS us-east-1 to AWS eu-west-1 "
        "over a weekend maintenance window."
    )

    constraints = (
        "1. Maximum acceptable downtime: 0 minutes (zero-downtime required)\n"
        "2. Must maintain data consistency — no data loss acceptable\n"
        "3. Rollback must be possible at any point\n"
        "4. Compliance: GDPR — EU data must not transit through US servers\n"
        "5. Must complete within 48-hour maintenance window\n"
        "6. All database connections must be encrypted in transit"
    )

    print(f"Task: {task[:80]}...")
    print(f"Constraints: {len(constraints.split(chr(10)))} hard requirements")
    print()

    result = planner_critic_refiner(
        task=task,
        constraints=constraints,
        quality_threshold=8,
        max_iterations=3,
        verbose=True,
    )

    print("\n" + "=" * 65)
    print("📊 PLANNER-CRITIC-REFINER RESULTS")
    print("=" * 65)
    print(f"  Iterations used:     {result['iterations_used']}")
    print(f"  Threshold achieved:  {'✅ Yes' if result['threshold_achieved'] else '⚠️  No'}")
    print(f"  Total LLM calls:     ~{result['iterations_used'] * 2} (plan + critique per iteration)")
    print()

    print("📋 FINAL PLAN (first 500 chars):")
    print("─" * 50)
    print(result["final_plan"][:500] + "...")
    print()

    if result["critiques"]:
        print("🔍 FINAL CRITIQUE (first 300 chars):")
        print("─" * 50)
        print(result["critiques"][-1][:300] + "...")

    print("\n" + "=" * 65)
    print("⚠️  Book warning: This pattern is significantly more expensive")
    print("   than Plan-and-Execute. Only use for high-stakes tasks.")
    print("=" * 65)

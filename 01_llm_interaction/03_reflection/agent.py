# ============================================================
# Pattern 7.3 — Reflection
# ============================================================
#
# BOOK DEFINITION:
#   After producing output, the controller sends a system prompt
#   asking the LLM to act as its own critic and evaluate what it
#   just produced. The LLM performs a reflection process that may
#   result in revised, improved output.
#
# TWO MODES (from book):
#   Reflection + CoT  → applied BEFORE releasing output
#                        LLM evaluates its draft: completeness,
#                        assumptions, logic, specificity
#   Reflection + ReAct → applied AFTER task completion
#                        LLM evaluates full action log for errors,
#                        produces corrective actions if needed
#
# PATTERN-SWITCHING CAPABILITY (key book insight):
#   Reflection can TRIGGER PATTERN CHANGES:
#   "If reflection identifies that a simpler prompt produced
#    insufficient output, it can recommend switching to CoT.
#    If CoT output reveals the need for real-world data, it can
#    recommend switching to ReAct."
#
# ARCHITECTURE:
#   Phase 1 — DRAFT:    First-pass LLM output
#   Phase 2 — REFLECT:  LLM critiques its own draft
#   Phase 3 — REVISE:   LLM incorporates critique into final output
# ============================================================

from deepagents import create_deep_agent

# ── PHASE 1: DRAFTER AGENT ────────────────────────────────────
#
# The first-pass agent that produces initial output.
# Its output will be evaluated by the Reflector.

DRAFTER_PROMPT = """You are a professional writer and analyst.

When given a task, produce your best initial response. Be thorough
but know that your output will be reviewed and improved.

Write clearly, structure your thoughts, and address all parts of
the request. Do not hold back — give your genuine best effort.
"""

drafter_agent = create_deep_agent(
    tools=[],
    system_prompt=DRAFTER_PROMPT,
)

# ── PHASE 2: REFLECTOR AGENT ──────────────────────────────────
#
# The critic agent that evaluates the draft.
# Uses a completely different system prompt to adopt a critic mindset.
# Book: "The LLM acts as its own critic and evaluates what it just produced."

REFLECTOR_PROMPT = """You are a rigorous quality reviewer and editor.

You will receive a draft response that another AI produced. Your job is
to critically evaluate it against these criteria:

## Evaluation Criteria

1. COMPLETENESS
   - Does it address ALL parts of the original request?
   - Are there missing perspectives or considerations?

2. ASSUMPTION VALIDITY
   - What assumptions were made? Are they stated or hidden?
   - Are any assumptions questionable or incorrect?

3. LOGICAL SOUNDNESS
   - Is the reasoning internally consistent?
   - Are conclusions actually supported by the arguments?

4. SPECIFICITY
   - Are claims vague where they should be concrete?
   - Are examples used where they would add clarity?

5. ACCURACY RISK
   - What claims could be wrong or outdated?
   - What should be verified before acting on this?

## Your Output Format

REFLECTION SCORE: X/10

STRENGTHS:
- (What the draft did well)

IDENTIFIED ISSUES:
- Issue 1: [description] → [suggested fix]
- Issue 2: [description] → [suggested fix]

VERDICT: PASS / NEEDS REVISION
(PASS if score ≥ 8, NEEDS REVISION otherwise)

IMPROVEMENT INSTRUCTIONS:
(Specific instructions for what the reviser must change)
"""

reflector_agent = create_deep_agent(
    tools=[],
    system_prompt=REFLECTOR_PROMPT,
)

# ── PHASE 3: REVISER AGENT ────────────────────────────────────
#
# Takes the original draft + reflection feedback → produces improved output.
# Book: "The Planner assumes the Refiner role when prompted with critic feedback."

REVISER_PROMPT = """You are an expert reviser. You will receive:
1. An original task/question
2. A first-pass draft response
3. A detailed reflection critique identifying specific issues

Your job is to produce a REVISED response that:
- Fixes every identified issue from the critique
- Preserves what was good in the original draft
- Addresses the original task completely and correctly
- Is clearly superior to the original draft

Label your output clearly as the REVISED RESPONSE.
"""

reviser_agent = create_deep_agent(
    tools=[],
    system_prompt=REVISER_PROMPT,
)


# ── REFLECTION PIPELINE ───────────────────────────────────────
#
# This function orchestrates the three-phase reflection process.
# It implements what the book calls "Reflection with Chain of Thought"
# (applied before releasing output).

def reflect_and_improve(
    task: str,
    max_iterations: int = 2,
    verbose: bool = True
) -> dict:
    """
    Run the full Reflection pipeline on a task.

    Phases:
        1. Draft    — produce initial response
        2. Reflect  — critique the draft
        3. Revise   — improve based on critique
        (repeat until PASS verdict or max_iterations reached)

    Args:
        task: The question or task to address
        max_iterations: Maximum reflection cycles (default 2)
        verbose: Print progress to console

    Returns:
        Dict with draft, all reflections, final_output, and iterations_used
    """
    history = {
        "task": task,
        "draft": None,
        "reflections": [],
        "final_output": None,
        "iterations_used": 0,
    }

    # ── Phase 1: Produce first draft ──────────────────────────
    if verbose:
        print("  📝 Phase 1: Drafter producing initial response...")

    draft_result = drafter_agent.invoke({
        "messages": [{"role": "user", "content": task}]
    })
    current_output = draft_result["messages"][-1].content
    history["draft"] = current_output

    if verbose:
        print(f"     Draft produced ({len(current_output.split())} words)")

    # ── Reflection Loop ────────────────────────────────────────
    for iteration in range(max_iterations):
        history["iterations_used"] = iteration + 1

        # ── Phase 2: Reflect on current output ────────────────
        if verbose:
            print(f"\n  🔍 Phase 2 (iteration {iteration+1}): Reflector evaluating...")

        reflection_input = (
            f"ORIGINAL TASK:\n{task}\n\n"
            f"DRAFT TO EVALUATE:\n{current_output}"
        )
        reflection_result = reflector_agent.invoke({
            "messages": [{"role": "user", "content": reflection_input}]
        })
        reflection = reflection_result["messages"][-1].content
        history["reflections"].append(reflection)

        if verbose:
            # Extract and show just the verdict line
            for line in reflection.split("\n"):
                if "VERDICT" in line or "SCORE" in line:
                    print(f"     {line.strip()}")

        # ── Check verdict ──────────────────────────────────────
        # Book: "Iteration terminates when quality threshold reached"
        if "VERDICT: PASS" in reflection.upper():
            if verbose:
                print("     ✅ Reflection verdict: PASS — output approved")
            break

        # ── Phase 3: Revise based on reflection ───────────────
        if verbose:
            print(f"  ✏️  Phase 3 (iteration {iteration+1}): Reviser improving draft...")

        revision_input = (
            f"ORIGINAL TASK:\n{task}\n\n"
            f"FIRST DRAFT:\n{current_output}\n\n"
            f"REFLECTION CRITIQUE:\n{reflection}"
        )
        revision_result = reviser_agent.invoke({
            "messages": [{"role": "user", "content": revision_input}]
        })
        current_output = revision_result["messages"][-1].content

        if verbose:
            print(f"     Revision produced ({len(current_output.split())} words)")

    history["final_output"] = current_output
    return history


# ── DEMO ──────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 65)
    print("📖 Pattern 7.3 — Reflection")
    print("=" * 65)
    print("Book principle: LLM critiques its own output → iterative improvement")
    print("Phases:         Draft → Reflect → Revise → (repeat if needed)")
    print()

    # ── Example 1: Technical explanation (likely to need improvement)
    print("━" * 65)
    print("EXAMPLE 1: Technical Explanation")
    print("━" * 65)
    task1 = (
        "Explain the CAP theorem to a junior developer who has "
        "never worked with distributed systems. Include concrete "
        "real-world examples and explain why it matters for their work."
    )
    print(f"Task: {task1}\n")

    result1 = reflect_and_improve(task1, max_iterations=2, verbose=True)

    print("\n--- ORIGINAL DRAFT ---")
    print(result1["draft"][:400] + "...\n")
    print("--- FINAL OUTPUT (after reflection) ---")
    print(result1["final_output"][:600] + "...")
    print(f"\n📊 Iterations used: {result1['iterations_used']}")

    # ── Example 2: Decision recommendation (assumptions matter)
    print("\n" + "━" * 65)
    print("EXAMPLE 2: Strategic Recommendation")
    print("━" * 65)
    task2 = (
        "Should a B2B SaaS company with $2M ARR and 40% YoY growth "
        "prioritize international expansion or enterprise upsell in 2025? "
        "Give a clear recommendation with reasoning."
    )
    print(f"Task: {task2}\n")

    result2 = reflect_and_improve(task2, max_iterations=2, verbose=True)

    print(f"\n📊 Iterations used: {result2['iterations_used']}")
    print("\n--- FINAL REFLECTION ---")
    print(result2["reflections"][-1][:400] + "...")

    print("\n" + "=" * 65)
    print("✅ Reflection ensures output quality before it reaches the user.")
    print("   Book: 'A single LLM cannot reliably check its own output'")
    print("   → That's why pattern 9.3 (Second-Pass Verification) uses")
    print("     a SEPARATE independent LLM for critical verification.")
    print("=" * 65)

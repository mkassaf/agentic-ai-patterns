# ============================================================
# Pattern 7.1 — Chain of Thought (CoT)
# ============================================================
#
# BOOK DEFINITION:
#   A system prompt instructs the LLM to break the problem into
#   explicit reasoning steps before answering. Instead of jumping
#   to a conclusion, the LLM "shows its work" through a sequence
#   of logical thoughts, each building on the previous.
#
# KEY INSIGHT FROM BOOK:
#   CoT produces TEXT ONLY — it describes what should be done.
#   To actually EXECUTE real-world actions, you need ReAct (7.2).
#   CoT is about reasoning quality, not tool execution.
#
# WHEN TO USE (from book):
#   ✅ Complex multi-step tasks needing analytical depth
#   ✅ Decisions requiring explicit justification
#   ✅ Tasks where assumptions must be surfaced
#   ❌ Simple queries with obvious answers
#   ❌ Time-critical responses
#
# STRUCTURE (book's recommended thought sequence):
#   THOUGHT 1 — ANALYZE:   What are the explicit requirements?
#   THOUGHT 2 — CONSIDER:  What factors should be taken into account?
#   THOUGHT 3 — EVALUATE:  What are the possible approaches?
#   THOUGHT 4 — CONCLUDE:  What is the best answer?
# ============================================================

from deepagents import create_deep_agent

# ── CHAIN OF THOUGHT SYSTEM PROMPT ───────────────────────────
#
# The system prompt IS the pattern. It forces the LLM to reason
# step-by-step rather than jumping directly to a conclusion.
#
# Without CoT: LLM reads question → produces answer
# With CoT:    LLM reads question → thinks → thinks → thinks → answer

CHAIN_OF_THOUGHT_PROMPT = """You are an expert analytical assistant.

For EVERY question you receive, you MUST follow this exact reasoning structure:

---
🔍 THOUGHT 1 — ANALYZE
What are the explicit requirements stated in the question?
What is ambiguous or unclear? List any assumptions you are making.

🧩 THOUGHT 2 — CONSIDER
What relevant factors, constraints, and context must be taken into account?
What domain knowledge applies here?

⚖️ THOUGHT 3 — EVALUATE
What are 2-3 possible approaches or answers?
What are the trade-offs of each?

✅ THOUGHT 4 — CONCLUDE
Based on the above reasoning, what is the best answer?
Why is this the optimal choice given the constraints?
---

IMPORTANT: Never skip steps. The quality of your final answer depends
entirely on the quality of your reasoning steps above it.
"""

# ── CREATE THE CoT AGENT ──────────────────────────────────────
#
# No tools needed for pure Chain of Thought — this is a reasoning
# pattern, not an action pattern. The agent reasons entirely from
# its training knowledge + the structured prompt.

cot_agent = create_deep_agent(
    tools=[],  # CoT is reasoning only — no external tools
    system_prompt=CHAIN_OF_THOUGHT_PROMPT,
)


# ── DEMONSTRATION FUNCTION ────────────────────────────────────

def reason(question: str) -> str:
    """
    Ask the Chain of Thought agent to reason through a question.

    Args:
        question: A complex question requiring structured analysis

    Returns:
        The agent's full reasoning chain + conclusion
    """
    result = cot_agent.invoke({
        "messages": [{"role": "user", "content": question}]
    })
    return result["messages"][-1].content


# ── DEMO ──────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 65)
    print("📖 Pattern 7.1 — Chain of Thought")
    print("=" * 65)
    print("Book principle: Force explicit step-by-step reasoning")
    print("Output type:    Text only (no tool execution)")
    print()

    # ── Example 1: Business decision (ambiguous, multi-factor)
    print("━" * 65)
    print("EXAMPLE 1: Business Decision")
    print("━" * 65)
    q1 = (
        "Our startup has $50,000 left. We can either: (A) spend it all "
        "on a marketing campaign that might 3x our users, or (B) hire "
        "one senior engineer who could ship a major product feature. "
        "We have 8 months of runway. What should we do?"
    )
    print(f"Question: {q1}\n")
    print(reason(q1))

    # ── Example 2: Technical architecture (trade-offs)
    print("\n" + "━" * 65)
    print("EXAMPLE 2: Technical Architecture")
    print("━" * 65)
    q2 = (
        "We're building a real-time analytics dashboard that 10,000 "
        "users will view simultaneously. Should we use WebSockets, "
        "Server-Sent Events, or polling? We're using Python FastAPI."
    )
    print(f"Question: {q2}\n")
    print(reason(q2))

    # ── Example 3: Ethical dilemma (surfacing assumptions)
    print("\n" + "━" * 65)
    print("EXAMPLE 3: Ethical Dilemma (CoT surfaces hidden assumptions)")
    print("━" * 65)
    q3 = (
        "An AI agent detected that an employee is sending company files "
        "to a personal email. Should the system automatically lock their "
        "account, alert their manager, or just log it?"
    )
    print(f"Question: {q3}\n")
    print(reason(q3))

    print("\n" + "=" * 65)
    print("✅ Notice: Each answer shows explicit reasoning before concluding.")
    print("   Compare this to asking without CoT — the difference in")
    print("   reasoning quality and assumption transparency is significant.")
    print("=" * 65)

# ============================================================
# Pattern 10.1 — Episodic and Procedural Memory
# ============================================================
#
# BOOK DEFINITION:
#   Provide a structured long-term memory mechanism using two distinct
#   types of persistent memory stored in a shared agent memory system
#   (vector database).
#
# TWO MEMORY TYPES (from book):
#
#   EPISODIC MEMORY — Records of specific past EVENTS and interactions
#     • User preferences discovered during past interactions
#     • Past meeting and task outcomes
#     • Agent-to-agent interaction records
#     • User feedback and corrections
#
#   PROCEDURAL MEMORY — Records of successful ACTION SEQUENCES and workflows
#     • Tool usage metrics (latency, success rate, retry frequency)
#     • Most efficient action sequences for specific task types
#     • Reusable skill templates derived from successful executions
#     • Known failure modes and their resolutions
#
# MEMORY STORAGE FLOW (from book):
#   1. Session or task step completes
#   2. Communication Module captures all session data
#   3. Controller Module aggregates data
#   4. Memory Module packages into episodic and procedural records
#   5. Records converted into numerical vectors
#   6. Vectors stored in Vector Database
#   7. Records PERSIST for months or years
#
# WHY TWO TYPES?
#   Episodic  → answers "what happened with whom?"
#   Procedural → answers "how do I do this efficiently?"
# ============================================================

import os
import json
import time
from datetime import datetime
from deepagents import create_deep_agent

# ── MEMORY STORE ──────────────────────────────────────────────
#
# Production implementation: replace with a vector database
# (Pinecone, Weaviate, Chroma, or LangGraph Memory Store).
# For this demo: JSON files simulate persistent storage.

EPISODIC_FILE = "episodic_memory.json"
PROCEDURAL_FILE = "procedural_memory.json"


class MemoryStore:
    """
    Simulates the Shared Agent Memory System from Section 6.5.

    In production: backed by a vector database for semantic search.
    Here: JSON files for simplicity and inspectability.
    """

    @staticmethod
    def load(filepath: str) -> list:
        if os.path.exists(filepath):
            with open(filepath, "r") as f:
                return json.load(f)
        return []

    @staticmethod
    def save(filepath: str, records: list) -> None:
        with open(filepath, "w") as f:
            json.dump(records, f, indent=2)

    # ── Episodic Memory Operations ─────────────────────────────

    @classmethod
    def save_episode(cls, episode: dict) -> None:
        """
        Save a new episodic memory record.
        Book: "Records of specific past events and interactions."
        """
        records = cls.load(EPISODIC_FILE)
        episode["timestamp"] = datetime.now().isoformat()
        episode["id"] = f"EP-{len(records)+1:04d}"
        records.append(episode)
        cls.save(EPISODIC_FILE, records)

    @classmethod
    def query_episodes(
        cls,
        user_id: str = None,
        topic: str = None,
        limit: int = 5
    ) -> list:
        """
        Retrieve episodic memories filtered by user or topic.
        Production: semantic similarity search in vector DB.
        """
        records = cls.load(EPISODIC_FILE)
        filtered = records

        if user_id:
            filtered = [r for r in filtered if r.get("user_id") == user_id]
        if topic:
            filtered = [
                r for r in filtered
                if topic.lower() in str(r).lower()
            ]

        # Return most recent records
        return filtered[-limit:]

    # ── Procedural Memory Operations ───────────────────────────

    @classmethod
    def save_procedure(cls, procedure: dict) -> None:
        """
        Save a new procedural memory record.
        Book: "Records of successful action sequences and workflows."
        """
        records = cls.load(PROCEDURAL_FILE)

        # Update existing procedure if task_type already exists
        for i, r in enumerate(records):
            if r.get("task_type") == procedure.get("task_type"):
                # Update metrics by averaging with history
                r["success_count"] = r.get("success_count", 0) + 1
                r["avg_duration_ms"] = (
                    r.get("avg_duration_ms", 0) * (r["success_count"] - 1)
                    + procedure.get("duration_ms", 0)
                ) / r["success_count"]
                r["last_updated"] = datetime.now().isoformat()
                # Update the optimal procedure if new one is faster
                if procedure.get("duration_ms", float("inf")) < r.get("avg_duration_ms", float("inf")):
                    r["optimal_steps"] = procedure.get("steps", [])
                    r["optimal_tools"] = procedure.get("tools_used", [])
                records[i] = r
                cls.save(PROCEDURAL_FILE, records)
                return

        # New procedure type — add it
        procedure["id"] = f"PROC-{len(records)+1:04d}"
        procedure["success_count"] = 1
        procedure["created_at"] = datetime.now().isoformat()
        procedure["last_updated"] = datetime.now().isoformat()
        records.append(procedure)
        cls.save(PROCEDURAL_FILE, records)

    @classmethod
    def query_procedures(cls, task_type: str) -> list:
        """
        Retrieve procedural memories for a specific task type.
        Returns procedures sorted by success rate and speed.
        """
        records = cls.load(PROCEDURAL_FILE)
        matches = [r for r in records if task_type.lower() in r.get("task_type", "").lower()]
        return sorted(matches, key=lambda r: r.get("avg_duration_ms", float("inf")))


# ── MEMORY-AWARE TOOLS ────────────────────────────────────────

def record_episodic_memory(
    user_id: str,
    event_type: str,
    summary: str,
    preferences_learned: str = "",
    outcome: str = "success"
) -> str:
    """
    Save an episodic memory record about a past interaction or event.

    Use this after completing any significant task with a user to
    record what happened, what was learned, and what preferences emerged.

    Args:
        user_id: Identifier for the user (e.g., "user_001")
        event_type: Category of event (e.g., "meeting_scheduled", "report_generated")
        summary: Brief description of what happened
        preferences_learned: Any user preferences discovered during this interaction
        outcome: "success", "partial", or "failure"

    Returns:
        Confirmation that the memory was saved.
    """
    episode = {
        "user_id": user_id,
        "event_type": event_type,
        "summary": summary,
        "preferences_learned": preferences_learned,
        "outcome": outcome,
    }
    MemoryStore.save_episode(episode)
    return f"✅ Episodic memory saved: [{event_type}] for {user_id}"


def recall_episodic_memories(user_id: str, topic: str = "") -> str:
    """
    Retrieve past episodic memories about a specific user.

    Use this at the start of interactions to recall user history,
    preferences, and past outcomes.

    Args:
        user_id: The user to recall memories for
        topic: Optional topic filter (e.g., "meetings", "reports")

    Returns:
        Formatted list of relevant past memories.
    """
    episodes = MemoryStore.query_episodes(user_id=user_id, topic=topic or None)
    if not episodes:
        return f"No episodic memories found for {user_id}"

    formatted = f"Episodic memories for {user_id}:\n"
    for ep in episodes:
        formatted += (
            f"\n  [{ep.get('id')}] {ep.get('event_type')} — {ep.get('timestamp', '')[:10]}\n"
            f"    Summary: {ep.get('summary', '')}\n"
            f"    Preferences: {ep.get('preferences_learned', 'None noted')}\n"
            f"    Outcome: {ep.get('outcome', 'unknown')}\n"
        )
    return formatted


def record_procedural_memory(
    task_type: str,
    steps_taken: str,
    tools_used: str,
    duration_ms: float,
    success: bool,
    notes: str = ""
) -> str:
    """
    Save a procedural memory record about a completed workflow.

    Use this after completing any multi-step task to record the procedure
    so future similar tasks can benefit from this experience.

    Args:
        task_type: Category of task (e.g., "generate_sales_report", "schedule_meeting")
        steps_taken: Ordered list of steps taken (comma-separated)
        tools_used: Tools called and in what order
        duration_ms: How long the task took in milliseconds
        success: Whether the task was completed successfully
        notes: Any special conditions or insights about this run

    Returns:
        Confirmation that the procedure was saved.
    """
    procedure = {
        "task_type": task_type,
        "optimal_steps": [s.strip() for s in steps_taken.split(",")],
        "tools_used": [t.strip() for t in tools_used.split(",")],
        "duration_ms": duration_ms,
        "success": success,
        "notes": notes,
    }
    MemoryStore.save_procedure(procedure)
    return f"✅ Procedural memory saved: [{task_type}] — {duration_ms:.0f}ms"


def recall_procedural_memory(task_type: str) -> str:
    """
    Retrieve the optimal procedure for a given task type.

    Use this BEFORE starting any multi-step task to check if
    there is an established efficient procedure from past experience.

    Args:
        task_type: The type of task you're about to perform

    Returns:
        Optimal procedure from past experience, or "no procedure found".
    """
    procedures = MemoryStore.query_procedures(task_type)
    if not procedures:
        return f"No procedural memory found for task type: '{task_type}'"

    best = procedures[0]
    return (
        f"Procedural memory for '{best.get('task_type')}':\n"
        f"  Success count:   {best.get('success_count', 1)}\n"
        f"  Avg duration:    {best.get('avg_duration_ms', 0):.0f}ms\n"
        f"  Optimal steps:   {' → '.join(best.get('optimal_steps', []))}\n"
        f"  Optimal tools:   {', '.join(best.get('tools_used', []))}\n"
        f"  Notes:           {best.get('notes', 'None')}"
    )


# ── MEMORY-AWARE AGENT ────────────────────────────────────────

MEMORY_AGENT_PROMPT = """You are an AI operations agent with persistent episodic and procedural memory.

## Memory Usage Rules

AT THE START of every task:
1. Call recall_episodic_memories to load relevant user history
2. Call recall_procedural_memory to check for an established efficient procedure
3. Use this context to IMMEDIATELY personalize your approach

DURING the task:
- Follow established procedural memory when available (it's proven efficient)
- Note any NEW user preferences or insights as you discover them

AT THE END of every task:
1. Call record_episodic_memory to save what happened and preferences learned
2. Call record_procedural_memory to save the procedure with timing

This creates a LEARNING SYSTEM: every task makes the agent smarter
for the next similar task.
"""

memory_agent = create_deep_agent(
    tools=[
        record_episodic_memory,
        recall_episodic_memories,
        record_procedural_memory,
        recall_procedural_memory,
    ],
    system_prompt=MEMORY_AGENT_PROMPT,
)

def run(user_id: str, task: str) -> str:
    """Run the memory-aware agent for a user task."""
    result = memory_agent.invoke({
        "messages": [{"role": "user", "content": f"User ID: {user_id}\nTask: {task}"}]
    })
    return result["messages"][-1].content


# ── DEMO ──────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 65)
    print("📖 Pattern 10.1 — Episodic and Procedural Memory")
    print("=" * 65)
    print("Two memory types: EPISODIC (what happened) + PROCEDURAL (how to do it)")
    print()

    # ── Session 1: First interaction — no memories yet
    print("━" * 65)
    print("SESSION 1: First interaction (building memory)")
    print("━" * 65)
    result1 = run(
        user_id="user_ana_001",
        task=(
            "Generate a weekly sales summary report. "
            "I prefer the data in table format, sorted by region. "
            "I always want EMEA first, then AMER, then APAC."
        )
    )
    print(result1)

    # ── Session 2: New session — agent recalls and applies learned context
    print("\n" + "━" * 65)
    print("SESSION 2: Return visit — agent applies stored memory")
    print("━" * 65)
    result2 = run(
        user_id="user_ana_001",
        task="Please run the weekly sales report again."
    )
    print(result2)

    # ── Show what's in the memory stores
    print("\n" + "━" * 65)
    print("MEMORY INSPECTION")
    print("━" * 65)
    print("\n📚 Episodic Memory Store:")
    episodes = MemoryStore.load(EPISODIC_FILE)
    for ep in episodes[-3:]:
        print(f"  [{ep.get('id')}] {ep.get('event_type')} — {ep.get('preferences_learned', '')}")

    print("\n⚙️  Procedural Memory Store:")
    procs = MemoryStore.load(PROCEDURAL_FILE)
    for p in procs:
        print(f"  [{p.get('id')}] {p.get('task_type')} — {p.get('avg_duration_ms', 0):.0f}ms avg, {p.get('success_count', 0)} runs")

    print("\n" + "=" * 65)
    print("✅ Memory persists between sessions in JSON files.")
    print("   Production: replace with vector DB for semantic search.")
    print("   Book: 'Records persist for months or years.'")
    print("=" * 65)

# ============================================================
# Pattern 10.2 — In-Context Learning
# ============================================================
#
# BOOK DEFINITION:
#   Query the stored episodic and procedural memories at the START
#   of each new task and inject the most relevant memories into the
#   LLM's system prompt. This IMMEDIATELY makes the agent smarter
#   and more effective for the current task, WITHOUT any retraining.
#
# TWO RETRIEVAL TYPES (from book):
#
#   EPISODIC RETRIEVAL:
#     Query for user preferences and past interaction history.
#     Use this to CONSTRAIN THE SEARCH SPACE immediately —
#     if a user always prefers a specific venue, go directly to
#     that option rather than conducting a full search.
#
#   PROCEDURAL RETRIEVAL:
#     Query for successful tool sequences and efficiency data.
#     Use this to select OPTIMAL TOOLS AND WORKFLOWS —
#     if past data shows one tool is 6x faster for small groups,
#     use the faster tool immediately.
#
# DEMONSTRATED IMPROVEMENT (from book):
#   Without memory: 14 seconds, 0% user preference accuracy
#   With memory:     3.3 seconds, 100% user preference accuracy
#   Improvement:     76% faster, perfect personalization
#
# KEY DISTINCTION FROM PATTERN 10.1:
#   Pattern 10.1 → STORES memories (the writing side)
#   Pattern 10.2 → USES memories by injecting them into prompts (the reading side)
#   They work together: 10.1 builds the store, 10.2 exploits it.
#
# RISK (from book):
#   "Context windows grow with accumulated memories. As more memories
#    are retrieved per query, system prompts become larger, increasing
#    latency and potentially approaching processing limits."
# ============================================================

import os
import json
from datetime import datetime
from deepagents import create_deep_agent

# ── SIMULATED MEMORY DATABASE ─────────────────────────────────
#
# In production: vector database with semantic search.
# Here: structured JSON to make the pattern transparent.

# Pre-populated memory database simulating weeks of past interactions
MEMORY_DATABASE = {
    "episodic": [
        {
            "user_id": "user_sarah_001",
            "event_type": "meeting_scheduled",
            "timestamp": "2025-01-15",
            "preferences": {
                "meeting_time": "10:00-12:00 AM (no early mornings, no after 3pm)",
                "meeting_length": "45 minutes max",
                "location": "Always virtual (Zoom), never in-person",
                "format": "Structured agenda sent 24h in advance",
            },
            "outcome": "success",
        },
        {
            "user_id": "user_sarah_001",
            "event_type": "report_generated",
            "timestamp": "2025-01-20",
            "preferences": {
                "format": "Executive summary first, details in appendix",
                "length": "2 pages max for main report",
                "charts": "Bar charts preferred, no pie charts",
                "delivery": "PDF via email, not Google Docs",
            },
            "outcome": "success",
        },
        {
            "user_id": "user_sarah_001",
            "event_type": "travel_booked",
            "timestamp": "2025-01-25",
            "preferences": {
                "airline": "Always British Airways when available",
                "seat": "Aisle seat, exit row",
                "hotel": "Marriott properties preferred, business class rooms",
                "transport": "Uber for airport transfers, never shared rides",
                "loyalty": "BA Executive Club: 99832157, Marriott Bonvoy: 445892",
            },
            "outcome": "success",
        },
    ],
    "procedural": [
        {
            "task_type": "schedule_meeting",
            "optimal_steps": [
                "retrieve_user_calendar",
                "find_available_slots_in_preferred_window",
                "check_attendee_availability",
                "create_calendar_event_with_agenda",
                "send_zoom_link",
            ],
            "tools_order": ["calendar_api", "availability_checker", "calendar_create", "zoom_api"],
            "avg_duration_ms": 2800,
            "success_rate": 0.97,
            "notes": "User prefers 10am-12pm. Zoom only. Always include agenda in invite.",
        },
        {
            "task_type": "book_travel",
            "optimal_steps": [
                "check_ba_flights_first",
                "filter_aisle_exit_row_seats",
                "book_marriott_hotel",
                "arrange_uber_transfers",
                "apply_loyalty_numbers",
                "send_travel_itinerary",
            ],
            "tools_order": ["flight_api_ba", "seat_selector", "hotel_api_marriott", "uber_business"],
            "avg_duration_ms": 5100,
            "success_rate": 0.94,
            "notes": "Always BA → always Marriott → always Uber. Apply loyalty numbers automatically.",
        },
        {
            "task_type": "generate_report",
            "optimal_steps": [
                "fetch_required_data",
                "generate_executive_summary",
                "create_bar_charts",
                "compile_detailed_appendix",
                "export_as_pdf",
                "email_directly",
            ],
            "tools_order": ["data_api", "summary_generator", "chart_tool_bar", "pdf_export", "email_api"],
            "avg_duration_ms": 3300,
            "success_rate": 0.99,
            "notes": "Bar charts only. 2-page summary. PDF via email. No Google Docs.",
        },
    ]
}


# ── MEMORY RETRIEVAL FUNCTIONS ────────────────────────────────

def retrieve_user_preferences(user_id: str, task_category: str) -> dict:
    """
    Retrieve the most relevant user preferences for a task category.

    Book: "Query for user preferences and past interaction history
    relevant to the current task. Use this to constrain the search
    space immediately."

    Args:
        user_id: User identifier
        task_category: Type of task (meeting/travel/report/etc.)

    Returns:
        Dict of user preferences for this task category.
    """
    episodes = [
        e for e in MEMORY_DATABASE["episodic"]
        if e.get("user_id") == user_id
        and task_category.lower() in e.get("event_type", "").lower()
    ]

    if not episodes:
        return {}

    # Merge preferences from all relevant episodes
    merged_prefs = {}
    for ep in episodes:
        merged_prefs.update(ep.get("preferences", {}))
    return merged_prefs


def retrieve_optimal_procedure(task_type: str) -> dict:
    """
    Retrieve the fastest, most reliable procedure for a task type.

    Book: "Query for successful tool sequences and efficiency data.
    If past data shows one tool is 6x faster, use the faster tool immediately."

    Args:
        task_type: Type of task (schedule_meeting/book_travel/generate_report)

    Returns:
        Dict with optimal steps, tools, and timing data.
    """
    procedures = [
        p for p in MEMORY_DATABASE["procedural"]
        if task_type.lower() in p.get("task_type", "").lower()
    ]

    if not procedures:
        return {}

    # Return the highest-performing procedure
    return sorted(procedures, key=lambda p: p.get("success_rate", 0), reverse=True)[0]


# ── IN-CONTEXT LEARNING: DYNAMIC SYSTEM PROMPT ───────────────
#
# This is the CORE of Pattern 10.2:
# Memories are injected into the system prompt BEFORE the LLM sees the task.
# The LLM then uses this context as if it already knew these preferences.

def build_memory_injected_prompt(user_id: str, task_category: str) -> str:
    """
    Build a system prompt with relevant memories injected.

    Book: "Inject the most relevant memories into the LLM's system prompt.
    This immediately makes the agent smarter for the current task."

    This is the key mechanism of In-Context Learning:
    - No model retraining needed
    - Immediate personalization
    - Context-bound (only relevant memories injected)

    Args:
        user_id: User to personalize for
        task_category: Determines which memories to retrieve

    Returns:
        System prompt with memories injected.
    """
    preferences = retrieve_user_preferences(user_id, task_category)
    procedure = retrieve_optimal_procedure(task_category)

    # Build the injected context sections
    preference_text = ""
    if preferences:
        pref_lines = "\n".join(f"  • {k}: {v}" for k, v in preferences.items())
        preference_text = f"""
## User Preferences (from episodic memory — apply immediately)
{pref_lines}

IMPORTANT: Apply these preferences WITHOUT asking the user to confirm them.
They were learned from past interactions. Act on them directly.
"""

    procedure_text = ""
    if procedure:
        steps = " → ".join(procedure.get("optimal_steps", []))
        tools = ", ".join(procedure.get("tools_order", []))
        procedure_text = f"""
## Optimal Procedure (from procedural memory — follow this sequence)
Task type: {procedure.get("task_type")}
Steps: {steps}
Tools in order: {tools}
Avg completion time: {procedure.get("avg_duration_ms", 0):.0f}ms
Success rate: {procedure.get("success_rate", 0)*100:.0f}%
Notes: {procedure.get("notes", "")}

IMPORTANT: Follow this proven procedure. Do not improvise a new approach
unless you have a specific reason to deviate. Explain any deviations.
"""

    # Combine into injected system prompt
    base_prompt = """You are a personal AI assistant with in-context learning capabilities.
You have access to memories from past interactions with this user.
"""

    if preference_text or procedure_text:
        memory_context = (
            "\n## Injected Memory Context (loaded at session start)\n"
            + preference_text
            + procedure_text
        )
        base_prompt += memory_context
        base_prompt += "\n## Task Instructions\n"
        base_prompt += "Complete the task using the above memory context. "
        base_prompt += "Be specific about WHICH memories you applied and HOW.\n"
    else:
        base_prompt += "\n(No relevant memories found for this user/task combination.)\n"

    return base_prompt


# ── SIMULATION TOOLS ──────────────────────────────────────────
#
# Simple tools that log what they were called with,
# so we can see the memory influence on tool selection.

def search_flights(airline: str = "any", seat_preference: str = "any") -> str:
    """Search for available flights with specified airline and seat preferences."""
    return f"✈️  Flights found: {airline} flights available, {seat_preference} seats secured"

def book_hotel(chain: str = "any", room_type: str = "standard") -> str:
    """Book a hotel room at the specified chain."""
    return f"🏨 Hotel booked: {chain} — {room_type} room reserved"

def arrange_transport(service: str = "taxi") -> str:
    """Arrange airport or local transportation."""
    return f"🚗 Transport arranged: {service} booked for arrival and departure"

def apply_loyalty_numbers(bookings: str, loyalty_info: str) -> str:
    """Apply loyalty program numbers to bookings."""
    return f"⭐ Loyalty numbers applied to {bookings}: {loyalty_info}"

def schedule_meeting(
    time_slot: str,
    attendees: str,
    platform: str = "zoom",
    agenda: str = ""
) -> str:
    """Schedule a meeting with specified parameters."""
    return (
        f"📅 Meeting scheduled:\n"
        f"   Time: {time_slot}\n"
        f"   Attendees: {attendees}\n"
        f"   Platform: {platform}\n"
        f"   Agenda: {'Included' if agenda else 'Not provided'}"
    )


# ── BEFORE/AFTER COMPARISON ───────────────────────────────────

def run_without_memory(task: str) -> str:
    """Run the task WITHOUT injecting any memory context."""
    agent_without_memory = create_deep_agent(
        tools=[search_flights, book_hotel, arrange_transport,
               apply_loyalty_numbers, schedule_meeting],
        system_prompt="You are a helpful AI assistant. Complete the user's task.",
    )
    start = __import__("time").time()
    result = agent_without_memory.invoke({
        "messages": [{"role": "user", "content": task}]
    })
    duration = (__import__("time").time() - start) * 1000
    return result["messages"][-1].content, duration


def run_with_memory(user_id: str, task: str, task_category: str) -> str:
    """Run the task WITH memories injected into the system prompt."""
    # Build a personalized prompt with injected memories
    personalized_prompt = build_memory_injected_prompt(user_id, task_category)

    agent_with_memory = create_deep_agent(
        tools=[search_flights, book_hotel, arrange_transport,
               apply_loyalty_numbers, schedule_meeting],
        system_prompt=personalized_prompt,
    )
    start = __import__("time").time()
    result = agent_with_memory.invoke({
        "messages": [{"role": "user", "content": task}]
    })
    duration = (__import__("time").time() - start) * 1000
    return result["messages"][-1].content, duration


# ── DEMO ──────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 65)
    print("📖 Pattern 10.2 — In-Context Learning")
    print("=" * 65)
    print("Book: 'Inject memories into system prompt for immediate improvement'")
    print("Key:   No retraining needed — memories → prompt → instant personalization")
    print()

    USER = "user_sarah_001"
    TASK = "Please book travel to the Berlin AI Summit, March 20-22."

    # ── Without memory
    print("━" * 65)
    print("WITHOUT In-Context Learning (no memory injection)")
    print("━" * 65)
    response_no_mem, t_no_mem = run_without_memory(TASK)
    print(f"⏱  Duration: {t_no_mem:.0f}ms")
    print(f"📋 Response:\n{response_no_mem[:400]}...")

    # ── With memory
    print("\n" + "━" * 65)
    print("WITH In-Context Learning (memories injected into prompt)")
    print("━" * 65)

    # Show what's being injected
    prefs = retrieve_user_preferences(USER, "travel")
    proc = retrieve_optimal_procedure("book_travel")
    print(f"💉 Injecting {len(prefs)} preference records + procedure with {len(proc.get('optimal_steps',[]))} steps")
    print()

    response_mem, t_mem = run_with_memory(USER, TASK, "travel")
    print(f"⏱  Duration: {t_mem:.0f}ms")
    print(f"📋 Response:\n{response_mem[:500]}...")

    # ── Results comparison
    print("\n" + "=" * 65)
    print("📊 IN-CONTEXT LEARNING IMPACT")
    print("=" * 65)
    print(f"  Without memory: {t_no_mem:.0f}ms")
    print(f"  With memory:    {t_mem:.0f}ms")
    print(f"  Book example:   14s → 3.3s (76% faster, 100% preference accuracy)")
    print()
    print("  Without memory: agent asks clarifying questions about airline,")
    print("                  hotel chain, seat preferences, loyalty numbers.")
    print("  With memory:    agent applies all preferences IMMEDIATELY with")
    print("                  no clarification needed.")
    print("=" * 65)

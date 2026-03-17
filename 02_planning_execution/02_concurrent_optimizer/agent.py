# ============================================================
# Pattern 8.2 — Concurrent Execution Optimizer
# ============================================================
#
# BOOK DEFINITION:
#   A Task Compiler converts the LLM's linear plan into a Directed
#   Acyclic Graph (DAG) that explicitly identifies which tasks depend
#   on each other and which can run concurrently.
#
# THE PROBLEM IT SOLVES:
#   "LLMs naturally produce linear step-by-step plans. Many plan steps
#    are actually independent and could run in parallel, but the LLM
#    lacks the inherent ability to identify which steps can be parallelized."
#
# DAG STRUCTURE (from book):
#   Nodes   → individual tasks
#   Edges   → dependencies (Task B depends on Task A)
#   Layers  → groups of tasks with no dependencies between them (parallel)
#   Sequential execution ONLY where true dependencies exist
#
# COMPONENTS:
#   1. Planner     → produces natural language plan (same as Plan-and-Execute)
#   2. Task Compiler → converts plan to DAG (identifies parallelism)
#   3. DAG Executor  → runs parallel layers concurrently, sequential where needed
#
# WHEN NOT TO USE (from book):
#   ❌ Tasks with naturally strong sequential flow
#   ❌ Very simple plans (DAG overhead exceeds savings)
#   ❌ Plans where parallelism introduces unacceptable state management complexity
# ============================================================

import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from typing import Optional
from deepagents import create_deep_agent

# ── DAG DATA STRUCTURES ───────────────────────────────────────

@dataclass
class Task:
    """Represents one node in the execution DAG."""
    id: str                          # Unique task identifier (e.g. "T1")
    name: str                        # Human-readable task name
    tool: str                        # Which tool to call
    params: dict                     # Tool parameters
    depends_on: list[str] = field(default_factory=list)  # Task IDs this depends on
    status: str = "pending"          # pending | running | done | error
    result: Optional[str] = None     # Tool output
    duration_ms: float = 0.0         # Execution time


# ── EXECUTION TOOLS ───────────────────────────────────────────
#
# Realistic tools with simulated latency so we can measure
# the actual speed improvement from parallelism.

def check_weather(city: str) -> str:
    """Check current weather conditions for a city."""
    time.sleep(0.3)  # Simulate API latency
    conditions = {"London": "15°C, Cloudy", "NYC": "22°C, Sunny", "Tokyo": "28°C, Humid"}
    return conditions.get(city, f"Weather for {city}: 20°C, Partly Cloudy")

def check_flight_prices(origin: str, destination: str, date: str) -> str:
    """Search for available flights and prices."""
    time.sleep(0.5)  # Simulate flight search latency
    return f"Flights {origin}→{destination} on {date}: Economy $340, Business $1,200"

def check_hotel_availability(city: str, checkin: str, nights: int = 3) -> str:
    """Check hotel availability and pricing."""
    time.sleep(0.4)  # Simulate hotel API latency
    return f"Hotels in {city} ({checkin}, {nights}n): Standard $120/n, Deluxe $210/n, Suite $380/n"

def get_local_events(city: str, date: str) -> str:
    """Fetch local events and attractions for a city on a given date."""
    time.sleep(0.3)  # Simulate events API latency
    return f"Events in {city} on {date}: Tech Conference (free), Food Festival ($25), Museum exhibit ($15)"

def check_visa_requirements(passport_country: str, destination: str) -> str:
    """Look up visa requirements for a given passport and destination."""
    time.sleep(0.2)  # Simulate visa API latency
    return f"Visa ({passport_country}→{destination}): No visa required. Passport valid for 6+ months needed."

def calculate_trip_budget(
    flight_cost: str,
    hotel_cost: str,
    days: int
) -> str:
    """Calculate total estimated trip budget from components."""
    time.sleep(0.1)  # Fast calculation
    # Extract rough numbers from the strings
    flight = 340  # economy baseline
    hotel = 120   # standard baseline
    total = flight + (hotel * days) + (50 * days)  # $50/day for food/activities
    return f"Estimated budget for {days} days: ${total:,} (flight + hotel + expenses)"

def generate_itinerary(
    destination: str,
    weather: str,
    events: str,
    budget: str
) -> str:
    """Synthesize all information into a final trip itinerary."""
    time.sleep(0.2)
    return (
        f"3-Day Itinerary for {destination}:\n"
        f"  Day 1: Arrival, hotel check-in, evening exploration\n"
        f"  Day 2: Events — {events[:50]}...\n"
        f"  Day 3: Leisure based on weather ({weather[:30]}...)\n"
        f"  {budget}"
    )


TOOL_MAP = {
    "check_weather": check_weather,
    "check_flight_prices": check_flight_prices,
    "check_hotel_availability": check_hotel_availability,
    "get_local_events": get_local_events,
    "check_visa_requirements": check_visa_requirements,
    "calculate_trip_budget": calculate_trip_budget,
    "generate_itinerary": generate_itinerary,
}


# ── TASK COMPILER ─────────────────────────────────────────────
#
# Book: "A dedicated architectural component sitting between the
# reasoning module and the controller module. Its role is to translate
# the natural language plan into an optimized execution graph."
#
# For this demo we hard-code a realistic DAG for a trip planning task.
# In production: use an LLM to analyze the plan and build the DAG,
# or use a rules engine that understands data flow dependencies.

def compile_trip_planning_dag(
    origin: str, destination: str, date: str, passport: str
) -> list[Task]:
    """
    The Task Compiler: converts a trip-planning task into a DAG.

    Analysis of dependencies:
    - Weather, flights, hotels, events, visa → ALL INDEPENDENT → run in parallel (Layer 1)
    - Budget calculation → depends on flight + hotel prices (Layer 2)
    - Itinerary generation → depends on weather + events + budget (Layer 3)

    Returns the DAG as a flat list of Tasks with dependency IDs.
    """
    return [
        # ── LAYER 1: All independent data fetches (run in PARALLEL) ──
        Task(
            id="T1", name="Check Weather",
            tool="check_weather",
            params={"city": destination},
            depends_on=[],          # No dependencies → Layer 1
        ),
        Task(
            id="T2", name="Check Flights",
            tool="check_flight_prices",
            params={"origin": origin, "destination": destination, "date": date},
            depends_on=[],          # No dependencies → Layer 1
        ),
        Task(
            id="T3", name="Check Hotels",
            tool="check_hotel_availability",
            params={"city": destination, "checkin": date, "nights": 3},
            depends_on=[],          # No dependencies → Layer 1
        ),
        Task(
            id="T4", name="Get Local Events",
            tool="get_local_events",
            params={"city": destination, "date": date},
            depends_on=[],          # No dependencies → Layer 1
        ),
        Task(
            id="T5", name="Check Visa Requirements",
            tool="check_visa_requirements",
            params={"passport_country": passport, "destination": destination},
            depends_on=[],          # No dependencies → Layer 1
        ),

        # ── LAYER 2: Budget (depends on T2 + T3) ──────────────────────
        Task(
            id="T6", name="Calculate Budget",
            tool="calculate_trip_budget",
            params={"flight_cost": "{T2}", "hotel_cost": "{T3}", "days": 3},
            depends_on=["T2", "T3"],  # Must wait for flights + hotels
        ),

        # ── LAYER 3: Itinerary (depends on T1 + T4 + T6) ─────────────
        Task(
            id="T7", name="Generate Itinerary",
            tool="generate_itinerary",
            params={
                "destination": destination,
                "weather": "{T1}",
                "events": "{T4}",
                "budget": "{T6}",
            },
            depends_on=["T1", "T4", "T6"],  # Must wait for weather + events + budget
        ),
    ]


# ── DAG EXECUTOR ──────────────────────────────────────────────
#
# The executor processes the DAG layer by layer.
# Tasks in the same layer (no dependencies on each other) run in parallel.
# Tasks in the next layer wait for all tasks in the current layer.

def execute_dag(tasks: list[Task], verbose: bool = True) -> dict:
    """
    Execute a DAG of tasks, running independent tasks in parallel.

    Book: "Execution layers group tasks with no dependencies between them."

    Args:
        tasks: List of Task objects forming the DAG
        verbose: Print execution progress

    Returns:
        Dict with results, timing, and execution statistics.
    """
    task_map = {t.id: t for t in tasks}
    results = {}  # task_id → result string
    total_start = time.time()

    # Identify layers: tasks ready when all their dependencies are done
    def get_ready_tasks(completed_ids: set) -> list[Task]:
        """Return tasks whose all dependencies have been completed."""
        return [
            t for t in tasks
            if t.status == "pending"
            and all(dep in completed_ids for dep in t.depends_on)
        ]

    completed_ids = set()
    layer_num = 0

    while True:
        ready = get_ready_tasks(completed_ids)
        if not ready:
            break  # All tasks complete

        layer_num += 1
        if verbose:
            task_names = [t.name for t in ready]
            mode = "⚡ PARALLEL" if len(ready) > 1 else "→  sequential"
            print(f"\n  Layer {layer_num} ({mode}): {task_names}")

        layer_start = time.time()

        # Run all ready tasks concurrently using thread pool
        with ThreadPoolExecutor(max_workers=len(ready)) as executor:
            future_to_task = {}

            for task in ready:
                task.status = "running"

                # Inject results from dependency tasks into parameters
                resolved_params = {}
                for key, val in task.params.items():
                    if isinstance(val, str) and val.startswith("{") and val.endswith("}"):
                        dep_id = val[1:-1]
                        resolved_params[key] = results.get(dep_id, "")
                    else:
                        resolved_params[key] = val

                tool_fn = TOOL_MAP.get(task.tool)
                if tool_fn:
                    future = executor.submit(tool_fn, **resolved_params)
                    future_to_task[future] = task

            # Collect results as they complete
            for future in as_completed(future_to_task):
                task = future_to_task[future]
                task_start = time.time()
                try:
                    result = future.result()
                    task.status = "done"
                    task.result = result
                    results[task.id] = result
                    completed_ids.add(task.id)

                    if verbose:
                        print(f"     ✅ {task.name}: {str(result)[:60]}...")
                except Exception as e:
                    task.status = "error"
                    task.result = str(e)
                    completed_ids.add(task.id)
                    if verbose:
                        print(f"     ❌ {task.name}: {e}")

        layer_duration = (time.time() - layer_start) * 1000
        if verbose:
            print(f"     Layer {layer_num} done in {layer_duration:.0f}ms")

    total_duration = (time.time() - total_start) * 1000
    sequential_estimate = sum(
        0.3 * 1000 for t in tasks  # rough 300ms per task
    )

    return {
        "tasks": tasks,
        "results": results,
        "total_duration_ms": total_duration,
        "sequential_estimate_ms": sequential_estimate,
        "speedup": sequential_estimate / total_duration if total_duration > 0 else 1,
        "layers_used": layer_num,
    }


# ── DEMO ──────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 65)
    print("📖 Pattern 8.2 — Concurrent Execution Optimizer")
    print("=" * 65)
    print("Book principle: Convert linear plan → DAG → parallel execution")
    print("Key component:  Task Compiler identifies parallelizable steps")
    print()

    # Build the DAG for a trip planning task
    dag = compile_trip_planning_dag(
        origin="London",
        destination="Tokyo",
        date="2025-03-15",
        passport="British",
    )

    print("📊 DAG Structure:")
    print("  Layer 1 (parallel): T1 Weather, T2 Flights, T3 Hotels, T4 Events, T5 Visa")
    print("  Layer 2 (waits T2+T3): T6 Budget")
    print("  Layer 3 (waits T1+T4+T6): T7 Itinerary")
    print()

    # Execute the DAG
    result = execute_dag(dag, verbose=True)

    print("\n" + "=" * 65)
    print("📊 PERFORMANCE COMPARISON")
    print("=" * 65)
    print(f"  Parallel (DAG) execution:  {result['total_duration_ms']:.0f}ms")
    print(f"  Sequential (linear) est.:  {result['sequential_estimate_ms']:.0f}ms")
    print(f"  Speedup factor:            {result['speedup']:.1f}x faster")
    print(f"  Layers executed:           {result['layers_used']}")
    print()
    print("📋 FINAL ITINERARY:")
    print(result["results"].get("T7", "No itinerary generated"))
    print("=" * 65)

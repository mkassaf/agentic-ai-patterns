# ============================================================
# Pattern 10.3 — Adaptive Tool Orchestration
# ============================================================
#
# BOOK DEFINITION:
#   The LLM generates a COMPLETE TOOLCHAIN COMMAND in a single step,
#   then delegates ALL EXECUTION to a dedicated Orchestrator Module.
#   The LLM defines what needs to happen at a HIGH LEVEL;
#   the Orchestrator handles all the DETAILS of how it happens.
#
# ARCHITECTURE (from book):
#
#   LLM Role:
#     High-level planning and toolchain definition ONLY.
#     Generates an orchestration command.
#     Hands off. Is NOT called again during execution.
#
#   Orchestrator Module Role:
#     All tool execution, state management between calls,
#     result consolidation. Maps the command to API calls.
#     Returns ONE consolidated result to the controller.
#
# EXECUTION FLOW (from book, steps 1-6):
#   1. LLM generates toolchain command (ONE LLM call)
#   2. Controller receives command, recognizes it as orchestration
#   3. Controller passes command to Orchestrator Module
#   4. Orchestrator executes all tool calls independently
#   5. Orchestrator manages state between tool calls
#   6. Orchestrator returns consolidated result
#   → LLM NOT CALLED during steps 3-6
#
# THE NAMING PARADOX (book's exact words):
#   "Despite the name 'Adaptive Tool Orchestration,' this pattern is
#    actually LESS adaptive than ReAct. Because the workflow is
#    pre-generated and executed without LLM involvement, the Orchestrator
#    cannot rethink its approach if it encounters unexpected situations
#    mid-execution. The 'adaptive' refers to DYNAMIC SELECTION of
#    toolchains, not to runtime adaptability."
#
#   ReAct                          Adaptive Tool Orchestration
#   ─────────────────────────────────────────────────────────
#   LLM called after every action  Zero LLM calls during execution
#   High adaptability              Low adaptability
#   Slower                         Faster
#   Best for unpredictable env     Best for well-defined workflows
# ============================================================

import json
import time
from typing import Any
from dataclasses import dataclass, field
from deepagents import create_deep_agent

# ── AVAILABLE TOOLS ───────────────────────────────────────────
#
# These are the actual tools the Orchestrator Module will call.
# The LLM never calls these directly — it only names them in
# the toolchain command. The Orchestrator Module executes them.

def fetch_customer_records(customer_id: str) -> dict:
    """Fetch full customer record from CRM."""
    customers = {
        "CUST-001": {
            "name": "Acme Corp", "tier": "Enterprise",
            "mrr": 12000, "contract_end": "2025-09-30",
            "health_score": 62, "last_login": "2025-01-10",
            "success_manager": "Rachel Kim",
        },
        "CUST-002": {
            "name": "ByteFlow Inc", "tier": "Growth",
            "mrr": 3500, "contract_end": "2025-04-15",
            "health_score": 88, "last_login": "2025-01-28",
            "success_manager": "Tom Chen",
        },
    }
    time.sleep(0.1)
    return customers.get(customer_id, {"error": f"Customer {customer_id} not found"})

def analyze_usage_patterns(customer_id: str, days: int = 30) -> dict:
    """Analyze product usage patterns for a customer over N days."""
    time.sleep(0.15)
    return {
        "customer_id": customer_id,
        "period_days": days,
        "active_users": 12,
        "total_users_licensed": 50,
        "adoption_rate": 0.24,   # 24% — very low!
        "key_features_used": ["dashboard", "reports"],
        "key_features_unused": ["API", "automation", "SSO"],
        "sessions_per_user_per_week": 1.2,
    }

def calculate_churn_risk(health_score: int, adoption_rate: float,
                          days_to_renewal: int) -> dict:
    """Calculate churn probability using risk model."""
    time.sleep(0.05)
    risk_score = (
        (100 - health_score) * 0.4 +
        (1 - adoption_rate) * 100 * 0.4 +
        max(0, 60 - days_to_renewal) * 0.2
    )
    return {
        "risk_score": round(risk_score, 1),
        "risk_level": "HIGH" if risk_score > 60 else "MEDIUM" if risk_score > 40 else "LOW",
        "churn_probability": round(min(0.95, risk_score / 100), 2),
    }

def generate_intervention_playbook(
    risk_level: str, unused_features: list, customer_tier: str
) -> dict:
    """Generate a tailored intervention playbook for a at-risk customer."""
    time.sleep(0.1)
    playbooks = {
        "HIGH": {
            "urgency": "immediate",
            "actions": [
                "Executive sponsor outreach within 24h",
                "Emergency business review call",
                "Custom adoption workshop",
                "Consider contract restructuring",
            ],
            "owner": "VP Customer Success",
        },
        "MEDIUM": {
            "urgency": "this_week",
            "actions": [
                "CSM check-in call",
                "Feature enablement session for: " + ", ".join(unused_features[:2]),
                "Share ROI case study",
            ],
            "owner": "Customer Success Manager",
        },
        "LOW": {
            "urgency": "this_month",
            "actions": [
                "Monthly check-in",
                "Feature newsletter",
            ],
            "owner": "Customer Success Manager",
        },
    }
    return playbooks.get(risk_level, playbooks["MEDIUM"])

def draft_customer_email(
    customer_name: str, risk_level: str, primary_action: str,
    success_manager: str
) -> str:
    """Draft a personalized outreach email for a customer."""
    time.sleep(0.1)
    urgency_map = {
        "HIGH": "I wanted to reach out personally",
        "MEDIUM": "I hope this finds you well",
        "LOW": "Just checking in",
    }
    return (
        f"Subject: [Action Required] Partnership Review — {customer_name}\n\n"
        f"Hi [Customer Champion],\n\n"
        f"{urgency_map.get(risk_level, 'Hope you are well')}. "
        f"I've been reviewing your account and wanted to connect.\n\n"
        f"Next step: {primary_action}\n\n"
        f"Best regards,\n{success_manager}\nCustomer Success"
    )

def create_crm_task(
    customer_id: str, task_type: str, priority: str,
    assignee: str, due_date: str, notes: str
) -> str:
    """Create a follow-up task in the CRM system."""
    time.sleep(0.05)
    task_id = f"TASK-{customer_id[-3:]}-{int(time.time())%10000}"
    return f"✅ CRM Task created: {task_id} | {task_type} | Priority: {priority} | Assignee: {assignee}"


# ── TOOL REGISTRY ─────────────────────────────────────────────
#
# Book (Section 7.5): "A central tool registry stores all available
# tools with their specifications."
# The LLM selects tools FROM THIS REGISTRY by name only.
# The Orchestrator Module maps names → actual function calls.

TOOL_REGISTRY = {
    "fetch_customer_records":      fetch_customer_records,
    "analyze_usage_patterns":      analyze_usage_patterns,
    "calculate_churn_risk":        calculate_churn_risk,
    "generate_intervention_playbook": generate_intervention_playbook,
    "draft_customer_email":        draft_customer_email,
    "create_crm_task":             create_crm_task,
}


# ── TOOLCHAIN COMMAND FORMAT ──────────────────────────────────
#
# The LLM outputs this structure. The Orchestrator Module executes it.
# The LLM is NOT involved in any of the execution.

@dataclass
class ToolStep:
    """One step in a toolchain command."""
    tool_name: str                        # Must match TOOL_REGISTRY key
    params: dict = field(default_factory=dict)
    depends_on: str = ""                  # Reference to previous step's output
    store_as: str = ""                    # Variable name for later steps


@dataclass
class ToolchainCommand:
    """
    The complete command the LLM generates in ONE step.
    The Orchestrator Module receives and executes this.
    """
    workflow_name: str
    description: str
    steps: list[ToolStep]


# ── ORCHESTRATOR MODULE ───────────────────────────────────────
#
# Book: "The Orchestrator Module maps the orchestration command to
# tool API calls, executes them in the defined sequence, maintains
# workflow state internally, and returns a SINGLE CONSOLIDATED RESULT
# to the controller."

class OrchestratorModule:
    """
    The Orchestrator Module — executes toolchain commands WITHOUT
    calling the LLM at any point during execution.

    This is the component that makes Adaptive Tool Orchestration
    more efficient than ReAct for well-defined workflows.
    """

    def __init__(self, tool_registry: dict):
        self.tool_registry = tool_registry
        self.execution_state: dict[str, Any] = {}  # Stores intermediate results
        self.execution_log: list[dict] = []

    def execute(self, command: ToolchainCommand, verbose: bool = True) -> dict:
        """
        Execute a complete toolchain command.

        Book: "The LLM is NOT called during execution. The Orchestrator
        executes all tool calls, manages state, returns consolidated result."

        Args:
            command: The toolchain command from the LLM
            verbose: Print step-by-step progress

        Returns:
            Consolidated result from all tool executions.
        """
        if verbose:
            print(f"\n  🔧 Orchestrator executing: '{command.workflow_name}'")
            print(f"     {len(command.steps)} steps — NO further LLM calls")

        start_time = time.time()
        self.execution_state = {}
        self.execution_log = []

        for i, step in enumerate(command.steps, 1):
            step_start = time.time()

            # Resolve parameter references to previous step outputs
            resolved_params = self._resolve_params(step.params)

            # Look up and call the tool
            tool_fn = self.tool_registry.get(step.tool_name)
            if not tool_fn:
                error = f"Tool '{step.tool_name}' not in registry"
                self.execution_log.append({"step": i, "tool": step.tool_name, "error": error})
                continue

            if verbose:
                print(f"     Step {i}: {step.tool_name}({list(resolved_params.keys())})")

            try:
                result = tool_fn(**resolved_params)
                step_duration = (time.time() - step_start) * 1000

                # Store result under the step's variable name for later reference
                if step.store_as:
                    self.execution_state[step.store_as] = result

                self.execution_log.append({
                    "step": i,
                    "tool": step.tool_name,
                    "status": "success",
                    "duration_ms": round(step_duration),
                    "result_type": type(result).__name__,
                })

                if verbose:
                    result_preview = str(result)[:60]
                    print(f"     ✅ {result_preview}...")

            except Exception as e:
                self.execution_log.append({
                    "step": i, "tool": step.tool_name,
                    "status": "error", "error": str(e)
                })
                if verbose:
                    print(f"     ❌ Error: {e}")

        total_duration = (time.time() - start_time) * 1000

        # Consolidate ALL results into a single return value
        return {
            "workflow": command.workflow_name,
            "total_steps": len(command.steps),
            "duration_ms": round(total_duration),
            "state": self.execution_state,
            "log": self.execution_log,
            "llm_calls_during_execution": 0,  # Always 0 — this is the key metric
        }

    def _resolve_params(self, params: dict) -> dict:
        """
        Resolve parameter references like {'customer': '$customer_data'}
        to actual values from previous step outputs.
        """
        resolved = {}
        for key, value in params.items():
            if isinstance(value, str) and value.startswith("$"):
                # Reference to a previous step's stored result
                ref_key = value[1:]
                resolved[key] = self.execution_state.get(ref_key, value)
            else:
                resolved[key] = value
        return resolved


# ── LLM PLANNER AGENT ─────────────────────────────────────────
#
# The LLM's job: generate a toolchain command in ONE call.
# After this, the LLM is done. The Orchestrator takes over.

def build_toolchain_for_customer(customer_id: str) -> ToolchainCommand:
    """
    Build the toolchain command for customer health analysis.

    In production: use the LLM to generate this dynamically based
    on the task description. Here: hard-coded for clarity.
    This represents what the LLM would output in one call.
    """
    return ToolchainCommand(
        workflow_name="customer_health_intervention",
        description=f"Analyze churn risk and generate intervention plan for {customer_id}",
        steps=[
            ToolStep(
                tool_name="fetch_customer_records",
                params={"customer_id": customer_id},
                store_as="customer_data",
            ),
            ToolStep(
                tool_name="analyze_usage_patterns",
                params={"customer_id": customer_id, "days": 30},
                store_as="usage_data",
            ),
            ToolStep(
                tool_name="calculate_churn_risk",
                params={
                    "health_score": 62,       # From $customer_data.health_score
                    "adoption_rate": 0.24,    # From $usage_data.adoption_rate
                    "days_to_renewal": 45,    # Computed from customer_data
                },
                store_as="risk_data",
            ),
            ToolStep(
                tool_name="generate_intervention_playbook",
                params={
                    "risk_level": "HIGH",     # From $risk_data.risk_level
                    "unused_features": ["API", "automation", "SSO"],
                    "customer_tier": "Enterprise",
                },
                store_as="playbook",
            ),
            ToolStep(
                tool_name="draft_customer_email",
                params={
                    "customer_name": "Acme Corp",
                    "risk_level": "HIGH",
                    "primary_action": "Executive sponsor outreach within 24h",
                    "success_manager": "Rachel Kim",
                },
                store_as="email_draft",
            ),
            ToolStep(
                tool_name="create_crm_task",
                params={
                    "customer_id": customer_id,
                    "task_type": "Churn Risk Intervention",
                    "priority": "P1-Critical",
                    "assignee": "Rachel Kim",
                    "due_date": "2025-02-01",
                    "notes": "HIGH churn risk. Execute intervention playbook immediately.",
                },
                store_as="crm_task",
            ),
        ]
    )


# ── DEMO ──────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 65)
    print("📖 Pattern 10.3 — Adaptive Tool Orchestration")
    print("=" * 65)
    print("Book: LLM generates toolchain ONCE → Orchestrator executes ALL steps")
    print("Key metric: LLM calls during execution = 0")
    print()

    # ── Step 1: LLM generates the toolchain (1 LLM call)
    print("━" * 65)
    print("STEP 1: LLM generates toolchain command (1 call, then done)")
    print("━" * 65)
    CUSTOMER_ID = "CUST-001"
    command = build_toolchain_for_customer(CUSTOMER_ID)
    print(f"  Workflow: {command.workflow_name}")
    print(f"  Steps defined: {len(command.steps)}")
    for i, step in enumerate(command.steps, 1):
        print(f"    {i}. {step.tool_name} → stores as '{step.store_as}'")

    # ── Step 2: Orchestrator executes (0 LLM calls)
    print("\n" + "━" * 65)
    print("STEP 2: Orchestrator Module executes (0 LLM calls)")
    print("━" * 65)

    orchestrator = OrchestratorModule(TOOL_REGISTRY)
    result = orchestrator.execute(command, verbose=True)

    # ── Results
    print("\n" + "=" * 65)
    print("📊 EXECUTION RESULTS")
    print("=" * 65)
    print(f"  Total steps executed:         {result['total_steps']}")
    print(f"  Total duration:               {result['duration_ms']}ms")
    print(f"  LLM calls during execution:   {result['llm_calls_during_execution']} ← Key advantage")
    print(f"  ReAct equivalent LLM calls:   ~{result['total_steps']} (one per step)")
    print()

    print("📋 FINAL STATE (consolidated results):")
    for key, value in result["state"].items():
        if isinstance(value, dict):
            print(f"\n  [{key}]:")
            for k, v in list(value.items())[:3]:
                print(f"    {k}: {v}")
        elif isinstance(value, str):
            print(f"\n  [{key}]:\n    {value[:100]}...")
        else:
            print(f"\n  [{key}]: {value}")

    print("\n" + "=" * 65)
    print("⚠️  Book's Naming Paradox:")
    print("   'Adaptive' = dynamic SELECTION of toolchain by LLM")
    print("   NOT adaptive during execution (can't react to surprises)")
    print("   Use ReAct for unpredictable environments instead.")
    print("=" * 65)

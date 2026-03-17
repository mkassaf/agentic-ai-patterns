# ============================================================
# Pattern 7.6 — Human-in-the-Loop
# ============================================================
#
# BOOK DEFINITION:
#   Human oversight, intervention, and teaching are incorporated
#   into the agent's workflow. The agent recognizes when it needs
#   help and actively requests human assistance. Critically, the
#   human not only provides information but TEACHES THE NEW SKILL
#   through demonstration — which the agent retains permanently.
#
# CRITICAL BOOK DISTINCTION:
#   "Human-in-the-Loop is NOT just about solving the immediate
#    problem — the agent permanently learns from the human
#    intervention and will NOT need help for the same situation again.
#    Each intervention expands the agent's permanent capability."
#
# TRIGGER (from book):
#   Agent encounters a GENUINELY UNFORESEEN OBSTACLE — one it has
#   no existing skill to handle — and would otherwise halt.
#
# PATTERN FLOW (from book):
#   1. Agent analyzes situation → recognizes its own limitations
#   2. Agent sends alert to human supervisor
#   3. Human provides verbal information (e.g., access code)
#   4. Human demonstrates the new skill (agent observes)
#   5. Agent's LLM processes observation → new learned skill
#   6. Agent applies skill independently to complete the task
#   7. Skill is RETAINED PERMANENTLY for future encounters
#
# VS HUMAN FEEDBACK LOOP (7.7):
#   Human-in-the-Loop   → ONE-TIME teaching of a new skill
#   Human Feedback Loop → CONTINUOUS quality improvement over time
# ============================================================

import os
import json
from deepagents import create_deep_agent

# ── SKILL STORE ───────────────────────────────────────────────
#
# The book says skills are "retained permanently."
# We implement this as a JSON file that persists between sessions.
# In production: use a database or vector store.

SKILL_FILE = "learned_skills.json"

def load_skills() -> dict:
    """Load all previously learned skills from persistent storage."""
    if os.path.exists(SKILL_FILE):
        with open(SKILL_FILE, "r") as f:
            return json.load(f)
    return {}

def save_skill(skill_name: str, skill_description: str, procedure: str) -> None:
    """
    Permanently save a new skill learned from human demonstration.

    Book: "Each intervention expands the agent's permanent capability."
    """
    skills = load_skills()
    skills[skill_name] = {
        "description": skill_description,
        "procedure": procedure,
        "learned_from": "human_demonstration",
    }
    with open(SKILL_FILE, "w") as f:
        json.dump(skills, f, indent=2)
    print(f"   💾 Skill '{skill_name}' saved to permanent memory")

def list_known_skills() -> dict:
    """Return all skills the agent has learned so far."""
    return load_skills()


# ── TOOLS ─────────────────────────────────────────────────────

def attempt_task(task_description: str, context: str = "") -> str:
    """
    Attempt to execute a task using known procedures and skills.

    Args:
        task_description: What the agent needs to do
        context: Additional context or parameters

    Returns:
        Result string, or an error indicating the agent is blocked.
    """
    skills = load_skills()

    # Check if we have a learned skill for this task type
    task_lower = task_description.lower()
    for skill_name, skill_data in skills.items():
        if any(keyword in task_lower for keyword in skill_name.lower().split("_")):
            return (
                f"✅ Executing using learned skill '{skill_name}':\n"
                f"   Procedure: {skill_data['procedure']}\n"
                f"   Context: {context}\n"
                f"   Result: Task completed successfully using stored procedure."
            )

    # No skill found — signal that human help is needed
    return (
        f"❌ BLOCKED: I don't know how to: '{task_description}'\n"
        f"   No matching skill found in my skill store.\n"
        f"   STATUS: Requesting human assistance."
    )


def request_human_help(
    situation: str,
    what_i_tried: str,
    what_i_need: str
) -> str:
    """
    Signal that the agent is blocked and needs human intervention.

    Book: "The agent recognizes when it needs help and actively
    requests human assistance."

    This tool formats and sends the help request to the human supervisor.

    Args:
        situation: Clear description of the obstacle encountered
        what_i_tried: What the agent attempted before calling for help
        what_i_need: Specific information or demonstration needed

    Returns:
        Acknowledgement that the help request was sent.
    """
    print("\n" + "🚨" * 20)
    print("🚨  AGENT REQUESTING HUMAN ASSISTANCE")
    print("🚨" * 20)
    print(f"\n📋 SITUATION:\n   {situation}")
    print(f"\n🔄 WHAT I TRIED:\n   {what_i_tried}")
    print(f"\n❓ WHAT I NEED:\n   {what_i_need}")
    print("\n" + "─" * 50)
    return "Help request sent to human supervisor. Awaiting response."


def learn_from_human(
    skill_name: str,
    skill_description: str,
    demonstrated_procedure: str
) -> str:
    """
    Record a new skill learned from human demonstration.

    Book: "The human demonstrates the new skill while the agent
    observes with its sensors. The agent's LLM processes the
    observation into a new learned skill."

    This is the core of what makes HITL different from just
    answering a question — the agent permanently expands its
    capability.

    Args:
        skill_name: Short identifier for the skill (e.g., "access_secure_room")
        skill_description: What this skill enables the agent to do
        demonstrated_procedure: Step-by-step procedure as demonstrated

    Returns:
        Confirmation that the skill was saved permanently.
    """
    save_skill(skill_name, skill_description, demonstrated_procedure)
    return (
        f"✅ Skill '{skill_name}' has been learned and saved permanently.\n"
        f"   I will be able to handle this situation independently in the future.\n"
        f"   No human intervention needed for this skill next time."
    )


# ── HUMAN-IN-THE-LOOP AGENT ───────────────────────────────────

HITL_PROMPT = """You are an autonomous operations agent using the Human-in-the-Loop pattern.

## Your Capability Awareness Protocol

Before attempting any task:
1. Check your known skills using the context provided
2. If you have a relevant skill, use attempt_task to execute it
3. If you are BLOCKED (no skill applies):
   a. Use request_human_help to alert a supervisor — be specific about what you need
   b. Wait for the human to provide information and demonstrate the solution
   c. Use learn_from_human to permanently store the new skill
   d. Then complete the task using your newly learned skill

## Critical Rules

- NEVER pretend to complete a task you don't know how to do
- ALWAYS be transparent when you are blocked
- ALWAYS learn from human demonstrations — don't just solve once, store the skill
- After learning, COMPLETE the original task to prove you can now do it

## Known Skills Available

{skills_context}

The goal is to EXPAND your capabilities over time. Each human intervention
should be the LAST TIME you need help with that type of task.
"""

def create_hitl_agent():
    """Create the HITL agent with current skill context injected."""
    skills = list_known_skills()
    if skills:
        skills_context = "\n".join(
            f"  • {name}: {data['description']}"
            for name, data in skills.items()
        )
    else:
        skills_context = "  (No skills learned yet)"

    return create_deep_agent(
        tools=[attempt_task, request_human_help, learn_from_human],
        system_prompt=HITL_PROMPT.format(skills_context=skills_context),
    )


# ── HUMAN TEACHER SIMULATOR ───────────────────────────────────
#
# Simulates what happens when the human arrives and teaches the agent.
# In a real system this would be live human interaction via an HMI.

def simulate_human_teaching(blocked_on: str) -> str:
    """
    Simulate a human supervisor arriving and teaching the agent.

    In production: the human physically demonstrates, provides codes,
    walks through procedures, etc. The agent observes and records.

    Returns:
        The procedure the human demonstrated (what the agent learns).
    """
    # Predefined teaching scenarios
    teachings = {
        "secure_server_room": (
            "access_secure_server_room",
            "Enter secured server rooms requiring badge + PIN",
            "1) Scan badge at card reader 2) Wait for green light 3) Enter PIN: 4721 "
            "4) Pull handle within 3 seconds 5) Log entry in the access logbook inside"
        ),
        "fire_suppression": (
            "fire_suppression_reset",
            "Reset fire suppression system after a triggered event",
            "1) Call facilities manager at ext. 4400 2) Wait for all-clear from fire marshal "
            "3) Open panel F3 on floor 2 4) Turn key to RESET 5) Press green button twice "
            "6) Verify panel shows green status"
        ),
        "vendor_api": (
            "vendor_api_authentication",
            "Authenticate with legacy vendor API using two-step process",
            "1) POST to /auth/legacy with your service account credentials "
            "2) Extract token from X-Legacy-Token header (NOT response body) "
            "3) Include token as Bearer in subsequent requests "
            "4) Token expires every 4 hours — implement refresh logic"
        ),
    }

    # Match situation to known teaching
    situation_lower = blocked_on.lower()
    for key, (skill_name, description, procedure) in teachings.items():
        if any(word in situation_lower for word in key.split("_")):
            print(f"\n👤 HUMAN SUPERVISOR: I'll show you how to handle this.")
            print(f"   Teaching: {description}")
            print(f"   Procedure: {procedure[:80]}...")
            return f"skill_name={skill_name}|description={description}|procedure={procedure}"

    return "Human demonstration not available for this scenario in the simulation."


# ── DEMO ──────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 65)
    print("📖 Pattern 7.6 — Human-in-the-Loop")
    print("=" * 65)
    print("Book principle: Agent is BLOCKED → requests help →")
    print("               human TEACHES → skill PERMANENTLY retained")
    print()

    # Show current skill inventory
    known = list_known_skills()
    print(f"📚 Known skills at startup: {len(known)}")
    for name in known:
        print(f"   • {name}")
    print()

    # ── Session 1: Agent encounters unknown situation
    print("━" * 65)
    print("SESSION 1: Agent encounters an unknown obstacle")
    print("━" * 65)

    agent = create_hitl_agent()
    result1 = agent.invoke({
        "messages": [{
            "role": "user",
            "content": (
                "I need you to go to the secure server room and replace "
                "the failed hard drive in rack B-7. The drive has already "
                "been identified and the replacement is waiting."
            )
        }]
    })
    print(f"\n🤖 Agent: {result1['messages'][-1].content}\n")

    # Simulate human arriving and teaching
    print("━" * 65)
    print("HUMAN ARRIVES AND TEACHES THE SKILL")
    print("━" * 65)
    teaching = simulate_human_teaching("secure server room")

    # Parse the teaching into learn_from_human arguments
    if "|" in teaching:
        parts = dict(p.split("=", 1) for p in teaching.split("|"))
        agent2 = create_hitl_agent()
        learn_result = agent2.invoke({
            "messages": [{
                "role": "user",
                "content": (
                    f"The human supervisor just demonstrated how to access the secure server room. "
                    f"Here is what they showed me:\n\n"
                    f"Skill: {parts['skill_name']}\n"
                    f"Description: {parts['description']}\n"
                    f"Procedure: {parts['procedure']}\n\n"
                    f"Please learn this skill permanently and then complete "
                    f"the original task of replacing the hard drive in rack B-7."
                )
            }]
        })
        print(f"\n🤖 Agent: {learn_result['messages'][-1].content}")

    # ── Session 2: NEW session — agent now has the skill
    print("\n" + "━" * 65)
    print("SESSION 2: Same task in a NEW session — skill is retained")
    print("━" * 65)

    agent3 = create_hitl_agent()  # Fresh agent, but loads saved skills
    result3 = agent3.invoke({
        "messages": [{
            "role": "user",
            "content": (
                "Please go to the secure server room and run the weekly "
                "backup verification check on all drives."
            )
        }]
    })
    print(f"\n🤖 Agent: {result3['messages'][-1].content}")

    print("\n" + "=" * 65)
    print("✅ Key result: The agent needed NO human help in Session 2.")
    print("   Book: 'Each intervention expands permanent capability.'")
    print(f"   Total skills learned: {len(list_known_skills())}")
    print("=" * 65)

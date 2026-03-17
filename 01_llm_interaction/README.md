# LLM Interaction Patterns — Chapter 7

Four patterns governing how the LLM reasons, acts, evaluates, and learns.

| Pattern | File | Output Type | Tools? | Best For |
|---------|------|-------------|--------|----------|
| Chain of Thought | `01_chain_of_thought/` | Structured reasoning text | ❌ No | Complex analysis needing justification |
| ReAct | `02_react/` | Tool calls + observations + answer | ✅ Yes | Tasks requiring real-world actions |
| Reflection | `03_reflection/` | Revised improved output | ❌ No | Quality-critical outputs |
| Human-in-the-Loop | `04_human_in_loop/` | Permanently learned skill | ✅ Yes | Novel obstacles, capability expansion |

## Pattern Decision Flow (from book Section 7)

```
Is the task complex and multi-step?
│
├─ YES → Does it need real-world data or actions?
│         ├─ YES → ReAct (7.2)
│         └─ NO  → Chain of Thought (7.1)
│
└─ NO → Simple query → answer directly (no pattern needed)

After generating output:
└─ Is quality critical? → Reflection (7.3)

Agent is completely blocked?
└─ Never seen this before → Human-in-the-Loop (7.6)
```

## Run Examples
```bash
python 01_llm_interaction/01_chain_of_thought/agent.py
python 01_llm_interaction/02_react/agent.py
python 01_llm_interaction/03_reflection/agent.py
python 01_llm_interaction/04_human_in_loop/agent.py
```

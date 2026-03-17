# Memory and Adaptive Action Patterns — Chapter 10

Three patterns that enable agents to transcend single-session reasoning.

| Pattern | File | Mechanism | Primary Benefit |
|---------|------|-----------|----------------|
| Episodic & Procedural Memory | `01_episodic_procedural/` | Persistent vector storage | Long-term learning and auditing |
| In-Context Learning | `02_in_context_learning/` | Memory injection into prompts | Immediate improvement, no retraining |
| Adaptive Tool Orchestration | `03_adaptive_tool_orchestration/` | Delegated toolchain execution | Efficient complex workflows |

## How They Work Together

```
Pattern 10.1 (Memory Store) ──writes──▶ [Vector DB]
                                              │
Pattern 10.2 (In-Context)   ◀──reads──────────┘
   │
   ▼
[Personalized System Prompt] ──▶ LLM ──▶ Pattern 10.3 (Toolchain Command)
                                                   │
                                                   ▼
                                         [Orchestrator Module]
                                         (executes, 0 LLM calls)
```

## Run Examples
```bash
python 04_memory_learning/01_episodic_procedural/agent.py
python 04_memory_learning/02_in_context_learning/agent.py
python 04_memory_learning/03_adaptive_tool_orchestration/agent.py
```

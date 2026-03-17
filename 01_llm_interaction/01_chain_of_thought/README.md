# Pattern 7.1 — Chain of Thought (CoT)

> *"A system prompt that instructs the LLM to break the problem into explicit reasoning steps before answering."* — Book, Section 7.1

## What Problem Does It Solve?

LLMs jump to answers without structured reasoning, making assumptions and missing key factors — particularly for complex multi-step tasks.

## How It Works

```
Without CoT:   Question ──────────────────────────▶ Answer
                         (LLM guesses/assumes)

With CoT:      Question ──▶ ANALYZE ──▶ CONSIDER ──▶ EVALUATE ──▶ CONCLUDE ──▶ Answer
                            (explicit structured thinking at every step)
```

## The Four-Thought Structure (from book)

| Thought | Label | Purpose |
|---------|-------|---------|
| THOUGHT 1 | ANALYZE | Surface explicit requirements and hidden assumptions |
| THOUGHT 2 | CONSIDER | Identify relevant factors and constraints |
| THOUGHT 3 | EVALUATE | Compare 2-3 possible approaches with trade-offs |
| THOUGHT 4 | CONCLUDE | Select best answer with justification |

## Critical Book Distinction

> *"CoT produces text only. To have the agent perform real actions, the ReAct pattern is required."*

| Pattern | Output | Can Execute Tools? |
|---------|--------|-------------------|
| Chain of Thought | Structured reasoning text | ❌ No |
| ReAct (7.2) | Tool calls + observations + answer | ✅ Yes |

## When to Use vs. Not Use

| ✅ Use CoT | ❌ Don't Use CoT |
|-----------|----------------|
| Complex multi-step analysis | Simple factual lookups |
| Decisions requiring justification | Time-critical responses |
| Tasks with hidden assumptions | Tasks with obvious answers |
| Option evaluation with trade-offs | Tasks where overthinking adds no value |

## Run It

```bash
python 01_llm_interaction/01_chain_of_thought/agent.py
```

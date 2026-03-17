# Planning & Execution Patterns — Chapter 8

These three patterns address how agents formulate and execute multi-step plans.

| Pattern | File | LLM Calls | Adaptability | Cost | Best For |
|---------|------|-----------|-------------|------|----------|
| Plan-and-Execute | `01_plan_and_execute/` | 1-2 total | Low | Low | Predictable tasks |
| Concurrent Optimizer | `02_concurrent_optimizer/` | 2 (plan+compile) | Low | Medium | Parallel-heavy tasks |
| Planner-Critic-Refiner | `03_planner_critic_refiner/` | Many (iterative) | Low | High | High-stakes tasks |

## Run Examples
```bash
python 02_planning_execution/01_plan_and_execute/agent.py
python 02_planning_execution/02_concurrent_optimizer/agent.py
python 02_planning_execution/03_planner_critic_refiner/agent.py
```

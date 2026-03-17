# Multi-Agent System Architectures — Chapter 6

Three patterns for organizing multiple agents into collaborative systems.

| Pattern | File | Agent Types | Communication | Best For |
|---------|------|-------------|--------------|----------|
| Orchestrator-Worker | `01_orchestrator_worker/` | Orchestrator + Reflex workers | Top-down delegation | Large decomposable tasks |
| Expert Team | `02_expert_team/` | Multiple goal-based experts | Peer-to-peer debate | Deep domain expertise |
| Hierarchical | `03_hierarchical/` | Main + sub-orchestrators + workers | Multi-layer cascade | Massive complex systems |

## The Three Architectures Compared (from book, Section 6.1)

```
Centralized (Orchestrator-Worker):
  [Orchestrator] → [Worker A] [Worker B] [Worker C]

Decentralized (Expert Team):
  [Expert A] ↔ [Expert B] ↔ [Expert C]
      ↓ (consensus) ↓
    [Entry Point Agent]

Hierarchical:
  [Main Orchestrator]
       ↓           ↓
  [Sub-Orch A]  [Sub-Orch B]
    ↓    ↓        ↓    ↓
  [W1] [W2]    [W3] [W4]
```

## Run Examples
```bash
python 03_multi_agent/01_orchestrator_worker/agent.py
python 03_multi_agent/02_expert_team/agent.py
python 03_multi_agent/03_hierarchical/agent.py
```

# ============================================================
# Pattern 7.2 — ReAct (Reasoning + Acting)
# ============================================================
#
# BOOK DEFINITION:
#   ReAct combines Chain of Thought reasoning with actual tool
#   execution in an iterative loop. Each reasoning step is followed
#   by a real action using an external tool, then an observation
#   of the result informs the next reasoning step.
#
# THE ReAct LOOP (from book):
#   THOUGHT    → LLM reasons about what to do next
#   ACTION     → LLM outputs a tool call command
#   [Controller calls the tool API]
#   OBSERVATION → tool result returned to LLM as context
#   → back to THOUGHT, informed by observation
#
# KEY INSIGHT FROM BOOK:
#   "The LLM decides which tools to use; the controller knows how
#    to access them. The LLM simply declares intent, and the
#    controller handles execution."
#
# VS CHAIN OF THOUGHT:
#   CoT  → produces a TEXT DESCRIPTION of what to do
#   ReAct → ACTUALLY DOES IT using real tool calls
#
# VS PLAN-AND-EXECUTE (8.1):
#   ReAct         → LLM called after EVERY action (expensive, adaptive)
#   Plan-Execute  → LLM called ONCE upfront (cheap, less adaptive)
# ============================================================

import os
import json
from typing import Literal
from deepagents import create_deep_agent

# ── TOOLS (the "Acting" part of ReAct) ───────────────────────
#
# Each tool represents one concrete action the agent can take
# in the real world. The agent's THOUGHT decides which to use;
# the result becomes its OBSERVATION.

def web_search(query: str, max_results: int = 3) -> dict:
    """
    Search the internet for current information.

    The agent uses this when it needs factual data it doesn't have
    or when information may have changed recently.

    Args:
        query: Search query string
        max_results: Number of results to return (1-5)

    Returns:
        Dict with search results including titles, snippets, and URLs.
    """
    try:
        from tavily import TavilyClient
        client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])
        return client.search(query, max_results=max_results)
    except ImportError:
        # Graceful mock if Tavily not installed
        return {
            "results": [
                {
                    "title": f"Mock result for: {query}",
                    "content": f"[Install tavily-python for real results] Simulated answer about: {query}",
                    "url": "https://example.com",
                }
            ]
        }
    except KeyError:
        return {"error": "Set TAVILY_API_KEY environment variable for real search."}


def calculate(expression: str) -> str:
    """
    Evaluate a mathematical expression and return the result.

    Use for any arithmetic, percentages, or numeric calculations
    the agent encounters during its reasoning.

    Args:
        expression: Math expression e.g. "150 * 0.07" or "(2024 - 1995) / 10"

    Returns:
        The computed result as a string.
    """
    try:
        # Whitelist-only evaluation for safety
        allowed = set("0123456789+-*/.() ")
        if not all(c in allowed for c in expression):
            return f"Error: unsafe characters in '{expression}'"
        result = eval(expression)
        return f"{expression} = {result}"
    except Exception as e:
        return f"Calculation error: {e}"


def read_document(content: str, question: str) -> str:
    """
    Analyze a provided document or text snippet and answer a specific
    question about its content.

    Use this when the user provides text they want analyzed — contracts,
    reports, emails, articles, etc.

    Args:
        content: The document text to analyze
        question: The specific question to answer about the document

    Returns:
        A focused answer based on the document content.
    """
    # In production: pass document to an LLM with RAG or
    # use a dedicated document analysis service.
    # For this demo we return a structured mock response.
    return (
        f"Document analysis complete.\n"
        f"Question asked: '{question}'\n"
        f"Document length: {len(content)} characters\n"
        f"Key finding: The document contains information relevant to your question. "
        f"In a production system this would be a real RAG pipeline result."
    )


def check_inventory(item_name: str) -> dict:
    """
    Check the current stock level of an item in the warehouse inventory.

    Args:
        item_name: The product name to look up

    Returns:
        Dict with stock_level, reorder_point, and supplier info.
    """
    # Simulated inventory database
    inventory = {
        "laptop":    {"stock": 15, "reorder_point": 10, "supplier": "TechSupply Co"},
        "keyboard":  {"stock": 3,  "reorder_point": 20, "supplier": "PeriphCo"},
        "monitor":   {"stock": 8,  "reorder_point": 5,  "supplier": "DisplayPro"},
        "headset":   {"stock": 0,  "reorder_point": 5,  "supplier": "AudioGear"},
        "webcam":    {"stock": 22, "reorder_point": 10, "supplier": "VisionTech"},
    }
    item = inventory.get(item_name.lower())
    if not item:
        return {"error": f"Item '{item_name}' not found in inventory"}
    item["item"] = item_name
    item["needs_reorder"] = item["stock"] <= item["reorder_point"]
    return item


def place_order(item_name: str, quantity: int, supplier: str) -> str:
    """
    Place a purchase order for an item from a supplier.

    Only call this AFTER confirming the item needs reordering via
    check_inventory. This triggers a real order in production.

    Args:
        item_name: Name of the item to order
        quantity: Number of units to order
        supplier: Supplier name from the inventory system

    Returns:
        Order confirmation string with order ID.
    """
    import random
    order_id = f"PO-{random.randint(10000, 99999)}"
    return (
        f"✅ Order placed successfully!\n"
        f"   Order ID:  {order_id}\n"
        f"   Item:      {item_name} × {quantity}\n"
        f"   Supplier:  {supplier}\n"
        f"   Status:    Pending confirmation (ETA 2-3 business days)"
    )


# ── ReAct SYSTEM PROMPT ───────────────────────────────────────
#
# The system prompt establishes the Thought-Action-Observation loop.
# Deep Agents implements ReAct automatically — the LLM's tool calls
# are the ACTION, and tool results are fed back as OBSERVATIONS.

REACT_PROMPT = """You are an intelligent operations assistant using the ReAct pattern.

## Your Reasoning Loop

For every task, follow this iterative process:

THOUGHT  → Reason about what you currently know and what you need next
ACTION   → Call a tool to gather information or take an action
OBSERVE  → Study the tool result carefully before continuing

Repeat THOUGHT → ACTION → OBSERVE until you have everything needed,
then provide a clear, complete final answer.

## Guidelines

- ALWAYS check inventory before placing any order
- Use calculate for any arithmetic — never do math in your head
- Use web_search only when you need current external information
- Be explicit in your THOUGHT steps about WHY you are calling each tool
- If a tool returns an error, reason about the error and try an alternative approach
"""

# ── CREATE THE ReAct AGENT ────────────────────────────────────
#
# The key difference from CoT: we pass TOOLS.
# Deep Agents manages the Thought-Action-Observation loop automatically.
# Each tool call IS the ACTION; the returned value IS the OBSERVATION.

react_agent = create_deep_agent(
    tools=[web_search, calculate, read_document, check_inventory, place_order],
    system_prompt=REACT_PROMPT,
)


def act(task: str) -> str:
    """Run the ReAct agent on a task."""
    result = react_agent.invoke({
        "messages": [{"role": "user", "content": task}]
    })
    return result["messages"][-1].content


# ── DEMO ──────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 65)
    print("📖 Pattern 7.2 — ReAct (Reasoning + Acting)")
    print("=" * 65)
    print("Book principle: Interleave THOUGHT → ACTION → OBSERVATION")
    print("Key feature:    LLM called after EVERY tool result")
    print()

    # ── Example 1: Multi-step inventory workflow
    # Agent must: check inventory → decide to order → place order
    print("━" * 65)
    print("EXAMPLE 1: Inventory Management (multi-step tool chain)")
    print("━" * 65)
    print("Task: Check keyboards and headsets, reorder anything low.\n")
    print(act(
        "Check the inventory for keyboards and headsets. "
        "If either is at or below reorder point, place an order for 50 units. "
        "Give me a summary of what you did and why."
    ))

    # ── Example 2: Research + calculation combo
    # Agent must: search for info → extract numbers → calculate
    print("\n" + "━" * 65)
    print("EXAMPLE 2: Research + Calculation (observation informs next thought)")
    print("━" * 65)
    print("Task: Find current Python version, calculate years since release.\n")
    print(act(
        "Search for the current Python version and when it was released. "
        "Then calculate how many months ago that was from 2025."
    ))

    print("\n" + "=" * 65)
    print("✅ ReAct vs CoT: ReAct actually EXECUTED real actions (tool calls).")
    print("   CoT would have only DESCRIBED what should be done.")
    print("=" * 65)

# ============================================================
# Pattern 6.4 — Hierarchical Multi-Agent System
# ============================================================
#
# BOOK DEFINITION:
#   Multiple orchestration layers distribute coordination
#   responsibility. The main orchestrator handles system-wide goals,
#   sub-orchestrators manage specific domains, and workers/expert
#   teams execute tasks.
#
# TYPICAL LAYER STRUCTURE (from book):
#   Layer 1: Main Orchestrator (Utility-Based)
#             → system-wide strategy and goal setting
#   Layer 2: Sub-Orchestrators (Goal-Based)
#             → domain management and worker coordination
#   Layer 3: Workers + Expert Teams
#             → task execution
#
# BOOK KEY INSIGHT:
#   "This is the most scalable and reliable agentic AI architecture.
#    It is also the most complex. Its hierarchical design means that
#    no individual agent is ever overwhelmed — each handles only the
#    scope appropriate to its level."
#
# THIS EXAMPLE: E-Commerce Order Processing System
#   L1: Chief Operations Agent (system-wide)
#   L2: Sub-Orchestrators for Inventory, Payment, Fulfillment, Support
#   L3: Domain workers under each sub-orchestrator
# ============================================================

from deepagents import create_deep_agent

# ════════════════════════════════════════════════════════════
# LAYER 3: WORKER AGENTS
# Narrow, focused single-task agents
# ════════════════════════════════════════════════════════════

# ── Inventory Workers ─────────────────────────────────────────

def check_stock(sku: str) -> dict:
    """Check current stock level for a product SKU."""
    inventory = {
        "LAPTOP-PRO-15": {"stock": 12, "reserved": 3, "available": 9},
        "MOUSE-WIRELESS": {"stock": 0, "reserved": 0, "available": 0},
        "KEYBOARD-MECH":  {"stock": 45, "reserved": 5, "available": 40},
        "MONITOR-4K-27":  {"stock": 7, "reserved": 2, "available": 5},
    }
    return inventory.get(sku, {"error": f"SKU {sku} not found"})

def reserve_item(sku: str, quantity: int, order_id: str) -> str:
    """Reserve stock for a specific order."""
    return f"✅ Reserved {quantity}x {sku} for order {order_id} (expires in 15 min)"

def trigger_restock(sku: str, quantity: int) -> str:
    """Trigger a purchase order to restock a low-inventory item."""
    return f"📦 Restock PO created: {quantity}x {sku} (ETA 3-5 business days)"

inventory_worker = create_deep_agent(
    tools=[check_stock, reserve_item, trigger_restock],
    system_prompt="""You are an Inventory Worker. Your ONLY job is inventory
management: check stock, reserve items, trigger restocking.
Report clearly: what you checked, what you found, what you did.""",
)

# ── Payment Workers ───────────────────────────────────────────

def validate_payment_method(card_token: str, amount: float) -> str:
    """Validate a payment method and check for sufficient funds."""
    if card_token.startswith("VALID"):
        return f"✅ Payment method valid. ${amount:.2f} can be charged."
    return f"❌ Payment declined. Card ending in ...{card_token[-4:]} rejected."

def charge_payment(card_token: str, amount: float, order_id: str) -> str:
    """Execute a payment charge for an order."""
    if card_token.startswith("VALID"):
        return f"✅ Charged ${amount:.2f} for order {order_id}. Transaction: TXN-{order_id[-6:]}"
    return f"❌ Charge failed for order {order_id}"

def issue_refund(order_id: str, amount: float, reason: str) -> str:
    """Issue a refund for an order."""
    return f"✅ Refund of ${amount:.2f} issued for order {order_id} ({reason}). ETA: 3-5 days"

payment_worker = create_deep_agent(
    tools=[validate_payment_method, charge_payment, issue_refund],
    system_prompt="""You are a Payment Worker. Your ONLY job is payment processing:
validate, charge, refund. Always validate before charging.
Report transaction IDs and final payment status clearly.""",
)

# ── Fulfillment Workers ───────────────────────────────────────

def create_shipment(order_id: str, address: str, items: str) -> str:
    """Create a shipping label and dispatch order."""
    import random
    tracking = f"TRK{random.randint(100000, 999999)}"
    return f"📦 Shipment created for {order_id}. Tracking: {tracking}. ETA: 2-3 business days."

def send_confirmation_email(customer_email: str, order_id: str, tracking: str) -> str:
    """Send order confirmation email to customer."""
    return f"📧 Confirmation sent to {customer_email} for order {order_id}"

def update_order_status(order_id: str, status: str) -> str:
    """Update the order status in the system."""
    valid_statuses = ["pending", "processing", "shipped", "delivered", "cancelled"]
    if status.lower() in valid_statuses:
        return f"✅ Order {order_id} status updated to: {status.upper()}"
    return f"❌ Invalid status: {status}"

fulfillment_worker = create_deep_agent(
    tools=[create_shipment, send_confirmation_email, update_order_status],
    system_prompt="""You are a Fulfillment Worker. Your ONLY job is shipping
and delivery: create shipments, send emails, update order status.
Always update status AFTER shipping. Report tracking numbers clearly.""",
)

# ── Support Workers ───────────────────────────────────────────

def lookup_order(order_id: str) -> str:
    """Look up order details from the order management system."""
    return (
        f"Order {order_id}:\n"
        f"  Status: Shipped\n"
        f"  Items: LAPTOP-PRO-15 × 1\n"
        f"  Total: $1,299.00\n"
        f"  Tracking: TRK839201\n"
        f"  Customer: customer@example.com"
    )

def escalate_to_human(issue: str, priority: str, customer_id: str) -> str:
    """Escalate a complex issue to a human support agent."""
    return f"🚨 Escalated (Priority: {priority}): '{issue}' for customer {customer_id}. Ticket #SUP-{customer_id[-4:]}"

support_worker = create_deep_agent(
    tools=[lookup_order, issue_refund, escalate_to_human],
    system_prompt="""You are a Customer Support Worker. Handle order inquiries,
process refunds for valid cases, and escalate complex issues.
Be empathetic and resolve issues in one interaction when possible.""",
)


# ════════════════════════════════════════════════════════════
# LAYER 2: SUB-ORCHESTRATORS
# Domain managers — each manages one business domain
# and coordinates its own workers
# ════════════════════════════════════════════════════════════

def call_inventory_worker(task: str) -> str:
    """Delegate an inventory task to the inventory worker team."""
    result = inventory_worker.invoke({"messages": [{"role": "user", "content": task}]})
    return result["messages"][-1].content

def call_payment_worker(task: str) -> str:
    """Delegate a payment task to the payment worker team."""
    result = payment_worker.invoke({"messages": [{"role": "user", "content": task}]})
    return result["messages"][-1].content

def call_fulfillment_worker(task: str) -> str:
    """Delegate a fulfillment task to the fulfillment worker team."""
    result = fulfillment_worker.invoke({"messages": [{"role": "user", "content": task}]})
    return result["messages"][-1].content

def call_support_worker(task: str) -> str:
    """Delegate a customer support task to the support worker team."""
    result = support_worker.invoke({"messages": [{"role": "user", "content": task}]})
    return result["messages"][-1].content

# Sub-Orchestrator 1: Order Processing Manager
order_processing_sub_orchestrator = create_deep_agent(
    tools=[call_inventory_worker, call_payment_worker, call_fulfillment_worker],
    system_prompt="""You are the Order Processing Sub-Orchestrator. You manage
the complete order processing pipeline for the e-commerce system.

Your scope: new orders from placement to shipment.
Your workers: inventory, payment, and fulfillment teams.

Order Processing Sequence:
1. Check inventory availability (inventory worker)
2. Reserve items if available (inventory worker)
3. Validate payment method (payment worker)
4. Charge payment (payment worker)
5. Create shipment (fulfillment worker)
6. Send confirmation email (fulfillment worker)
7. Update order status to "processing" then "shipped" (fulfillment worker)

If ANY step fails, report the failure to the main orchestrator immediately.
Do NOT proceed to the next step if a critical step fails.
""",
)

# Sub-Orchestrator 2: Customer Service Manager
customer_service_sub_orchestrator = create_deep_agent(
    tools=[call_support_worker, call_payment_worker],
    system_prompt="""You are the Customer Service Sub-Orchestrator. You manage
all post-purchase customer interactions.

Your scope: order inquiries, returns, refunds, complaints.
Your workers: support worker and payment worker (for refunds).

For each customer issue:
1. Look up the order details first
2. Assess what resolution is appropriate
3. Execute resolution (refund, update, escalate)
4. Confirm resolution to the main orchestrator
""",
)


# ════════════════════════════════════════════════════════════
# LAYER 1: MAIN ORCHESTRATOR
# System-wide strategy and coordination
# Routes to appropriate sub-orchestrators
# ════════════════════════════════════════════════════════════

def route_to_order_processing(task: str) -> str:
    """
    Route an order processing task to the Order Processing Sub-Orchestrator.

    Use for: new orders, order updates, inventory and payment coordination.
    """
    print(f"\n  🏭 → Order Processing Sub-Orchestrator: {task[:60]}...")
    result = order_processing_sub_orchestrator.invoke({
        "messages": [{"role": "user", "content": task}]
    })
    return result["messages"][-1].content

def route_to_customer_service(task: str) -> str:
    """
    Route a customer service task to the Customer Service Sub-Orchestrator.

    Use for: customer complaints, refund requests, order inquiries, returns.
    """
    print(f"\n  🎧 → Customer Service Sub-Orchestrator: {task[:60]}...")
    result = customer_service_sub_orchestrator.invoke({
        "messages": [{"role": "user", "content": task}]
    })
    return result["messages"][-1].content

def get_system_status() -> str:
    """Get overall system health and performance metrics."""
    return (
        "System Status: ✅ Operational\n"
        "  Orders processed today: 1,247\n"
        "  Payment success rate: 97.3%\n"
        "  Fulfillment on-time rate: 94.1%\n"
        "  Customer satisfaction: 4.6/5\n"
        "  Active issues: 3 (1 high, 2 low priority)"
    )

main_orchestrator = create_deep_agent(
    tools=[route_to_order_processing, route_to_customer_service, get_system_status],
    system_prompt="""You are the Chief Operations AI — the Layer 1 Main Orchestrator
of the e-commerce operations system.

## Your Role (system-wide strategy)

You do NOT handle individual tasks directly. You route to the right domain:

- route_to_order_processing  → for new orders, inventory, payments, shipping
- route_to_customer_service  → for complaints, refunds, inquiries
- get_system_status          → for overall system health check

## Decision Logic

Analyze each incoming request:
1. Is this a new order or order update? → route_to_order_processing
2. Is this a customer complaint or post-purchase issue? → route_to_customer_service
3. Is this a status or monitoring query? → get_system_status
4. Complex cross-domain issue? → handle each domain separately in sequence

## Reporting

After routing, synthesize all sub-orchestrator responses into a clear,
executive-level summary of what happened and what the outcome was.
""",
)


# ── DEMO ──────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 65)
    print("📖 Pattern 6.4 — Hierarchical Multi-Agent System")
    print("=" * 65)
    print("Layer 1: Main Orchestrator (Chief Ops)")
    print("Layer 2: Order Processing | Customer Service Sub-Orchestrators")
    print("Layer 3: Inventory | Payment | Fulfillment | Support Workers")
    print()

    # ── Scenario 1: New order (crosses multiple Layer 3 workers)
    print("━" * 65)
    print("SCENARIO 1: New Order Placement")
    print("━" * 65)

    result1 = main_orchestrator.invoke({
        "messages": [{
            "role": "user",
            "content": (
                "Process this new order:\n"
                "  Order ID: ORD-2025-8847\n"
                "  Customer: john@example.com\n"
                "  Item: LAPTOP-PRO-15 × 1\n"
                "  Payment token: VALID-CARD-4242\n"
                "  Shipping address: 42 Tech Street, London, EC1A 1BB\n"
                "  Total: $1,299.00"
            )
        }]
    })
    print(f"\n📋 Main Orchestrator Result:\n{result1['messages'][-1].content}")

    # ── Scenario 2: Customer refund request
    print("\n" + "━" * 65)
    print("SCENARIO 2: Customer Service Request")
    print("━" * 65)

    result2 = main_orchestrator.invoke({
        "messages": [{
            "role": "user",
            "content": (
                "Customer complaint:\n"
                "  Customer: jane@example.com\n"
                "  Order ID: ORD-2025-7711\n"
                "  Issue: Product arrived damaged. Requesting full refund.\n"
                "  Order value: $450.00"
            )
        }]
    })
    print(f"\n📋 Main Orchestrator Result:\n{result2['messages'][-1].content}")

    print("\n" + "=" * 65)
    print("✅ Three-layer hierarchy in action:")
    print("   L1 routed → L2 coordinated → L3 executed")
    print("   No single agent handled the full complexity.")
    print("   Book: 'Each agent handles only the scope for its level.'")
    print("=" * 65)

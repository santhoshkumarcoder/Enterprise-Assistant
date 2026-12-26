"""Approved schema metadata for the SQL Agent (spec 7.2, 7.3). This is the only database
structure the drafter is shown, and the only tables app/sql/validator.py will accept."""

ALLOWED_TABLES = [
    "sales.customers",
    "sales.products",
    "sales.orders",
    "sales.order_items",
]

SCHEMA_METADATA = {
    "sales.customers": {
        "description": "One row per customer.",
        "columns": {
            "customer_id": "integer, primary key",
            "name": "text, customer name",
            "segment": "text, one of 'enterprise', 'smb', 'consumer'",
            "created_at": "timestamptz, when the customer record was created",
        },
    },
    "sales.products": {
        "description": "One row per product.",
        "columns": {
            "product_id": "integer, primary key",
            "name": "text, product name",
            "category": "text, e.g. 'subscription' or 'services'",
        },
    },
    "sales.orders": {
        "description": "One row per order placed by a customer.",
        "columns": {
            "order_id": "integer, primary key",
            "customer_id": "integer, references sales.customers",
            "order_date": "date, when the order was placed",
            "status": "text, one of 'completed', 'cancelled', 'pending'",
        },
    },
    "sales.order_items": {
        "description": "One row per product line within an order.",
        "columns": {
            "order_item_id": "integer, primary key",
            "order_id": "integer, references sales.orders",
            "product_id": "integer, references sales.products",
            "quantity": "integer, units ordered",
            "unit_price": "numeric, price per unit at the time of the order",
        },
    },
}


def render_schema_for_prompt() -> str:
    lines = []
    for table, meta in SCHEMA_METADATA.items():
        lines.append(f"- {table}: {meta['description']}")
        for col, desc in meta["columns"].items():
            lines.append(f"    - {col}: {desc}")
    return "\n".join(lines)

"""PO header status computed from its lines."""


def refresh_po_status(conn, po_id):
    """Recompute the PO header status from its lines and return it."""
    rows = conn.execute(
        "SELECT status FROM purchase_order_items WHERE po_id = ?", (po_id,)
    ).fetchall()
    if not rows:
        raise ValueError(f"PO {po_id} has no lines")
    statuses = {row["status"] for row in rows}
    if statuses == {"RECEIVED"}:
        status = "RECEIVED"
    elif statuses == {"OPEN"}:
        status = "OPEN"
    else:
        status = "PARTIAL"
    conn.execute(
        "UPDATE purchase_orders SET status = ? WHERE id = ?", (status, po_id)
    )
    conn.commit()
    return status
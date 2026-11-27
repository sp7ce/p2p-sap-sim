"""Invoice verification with 3-way match (SAP MIRO)."""

PRICE_TOLERANCE = 0.01


def post_invoice(conn, po_id, quantity, unit_price):
    """Post an invoice, run the 3-way match, and return (id, match_status)."""
    po = conn.execute(
        "SELECT quantity, unit_price FROM purchase_orders WHERE id = ?",
        (po_id,),
    ).fetchone()
    if po is None:
        raise ValueError(f"PO {po_id} does not exist")
    if quantity <= 0:
        raise ValueError("Invoiced quantity must be greater than 0")

    received = conn.execute(
        "SELECT COALESCE(SUM(quantity), 0) AS total "
        "FROM goods_receipts WHERE po_id = ?",
        (po_id,),
    ).fetchone()["total"]

    status = three_way_match(
        po["quantity"], po["unit_price"], received, quantity, unit_price
    )
    cur = conn.execute(
        "INSERT INTO invoices (po_id, quantity, unit_price, match_status) "
        "VALUES (?, ?, ?, ?)",
        (po_id, quantity, unit_price, status),
    )
    conn.commit()
    return cur.lastrowid, status


def three_way_match(po_qty, po_price, gr_qty, inv_qty, inv_price):
    """Compare PO, goods receipt and invoice. Return a status string."""
    if inv_qty > gr_qty:
        return "BLOCKED_QTY"
    if inv_qty > po_qty:
        return "BLOCKED_QTY"
    if abs(inv_price - po_price) > PRICE_TOLERANCE:
        return "BLOCKED_PRICE"
    return "MATCHED"
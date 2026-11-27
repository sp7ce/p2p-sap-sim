"""Goods receipts (SAP MIGO)."""


def post_gr(conn, po_id, quantity):
    """Post a goods receipt against a PO and return its id."""
    po = conn.execute(
        "SELECT quantity, status FROM purchase_orders WHERE id = ?", (po_id,)
    ).fetchone()
    if po is None:
        raise ValueError(f"PO {po_id} does not exist")
    if quantity <= 0:
        raise ValueError("Received quantity must be greater than 0")
    already = conn.execute(
        "SELECT COALESCE(SUM(quantity), 0) AS total "
        "FROM goods_receipts WHERE po_id = ?",
        (po_id,),
    ).fetchone()["total"]
    if already + quantity > po["quantity"]:
        raise ValueError(
            f"PO {po_id}: ordered {po['quantity']}, already received {already}, "
            f"cannot receive {quantity} more"
        )
    cur = conn.execute(
        "INSERT INTO goods_receipts (po_id, quantity) VALUES (?, ?)",
        (po_id, quantity),
    )
    if already + quantity == po["quantity"]:
        conn.execute(
            "UPDATE purchase_orders SET status = 'RECEIVED' WHERE id = ?",
            (po_id,),
        )
    conn.commit()
    return cur.lastrowid


def total_received(conn, po_id):
    """Return the total quantity received for a PO."""
    return conn.execute(
        "SELECT COALESCE(SUM(quantity), 0) AS total "
        "FROM goods_receipts WHERE po_id = ?",
        (po_id,),
    ).fetchone()["total"]
"""Purchase orders (SAP ME21N)."""


def create_po(conn, pr_id, vendor_id):
    """Create a PO from an APPROVED requisition and return its id."""
    pr = conn.execute(
        "SELECT material_id, quantity, status FROM purchase_requisitions "
        "WHERE id = ?",
        (pr_id,),
    ).fetchone()
    if pr is None:
        raise ValueError(f"Requisition {pr_id} does not exist")
    if pr["status"] != "APPROVED":
        raise ValueError(
            f"Requisition {pr_id} is {pr['status']}, only APPROVED can become a PO"
        )
    material = conn.execute(
        "SELECT price FROM materials WHERE id = ?", (pr["material_id"],)
    ).fetchone()
    cur = conn.execute(
        "INSERT INTO purchase_orders "
        "(pr_id, vendor_id, material_id, quantity, unit_price) "
        "VALUES (?, ?, ?, ?, ?)",
        (pr_id, vendor_id, pr["material_id"], pr["quantity"], material["price"]),
    )
    conn.execute(
        "UPDATE purchase_requisitions SET status = 'ORDERED' WHERE id = ?",
        (pr_id,),
    )
    conn.commit()
    return cur.lastrowid
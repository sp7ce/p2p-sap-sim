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


def create_po_multi(conn, vendor_id, items):
    """Create a PO with several lines and return its id.

    items is a list of (material_id, plant_id, quantity, unit_price).
    Lines are numbered 10, 20, 30, like in SAP.
    """
    if not items:
        raise ValueError("A PO needs at least one line")
    for material_id, plant_id, quantity, unit_price in items:
        if quantity <= 0:
            raise ValueError("Line quantity must be greater than 0")
        if unit_price < 0:
            raise ValueError("Line price cannot be negative")
    try:
        cur = conn.execute(
            "INSERT INTO purchase_orders (vendor_id) VALUES (?)", (vendor_id,)
        )
        po_id = cur.lastrowid
        item_no = 10
        for material_id, plant_id, quantity, unit_price in items:
            conn.execute(
                "INSERT INTO purchase_order_items "
                "(po_id, item_no, material_id, plant_id, quantity, unit_price) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (po_id, item_no, material_id, plant_id, quantity, unit_price),
            )
            item_no += 10
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return po_id
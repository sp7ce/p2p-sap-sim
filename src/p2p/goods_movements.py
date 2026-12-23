"""Goods receipts per PO line with stock ledger (SAP MIGO, movement 101)."""

MOVEMENT_GR = "101"


def post_gr_item(conn, po_id, item_no, storage_location_id, quantity):
    """Receive goods for one PO line and return the movement id."""
    if quantity <= 0:
        raise ValueError("Received quantity must be greater than 0")

    item = conn.execute(
        "SELECT id, material_id, plant_id, quantity FROM purchase_order_items "
        "WHERE po_id = ? AND item_no = ?",
        (po_id, item_no),
    ).fetchone()
    if item is None:
        raise ValueError(f"PO {po_id} has no item {item_no}")

    location = conn.execute(
        "SELECT plant_id FROM storage_locations WHERE id = ?",
        (storage_location_id,),
    ).fetchone()
    if location is None:
        raise ValueError(f"Storage location {storage_location_id} does not exist")
    if location["plant_id"] != item["plant_id"]:
        raise ValueError("Storage location belongs to a different plant than the PO line")

    already = conn.execute(
        "SELECT COALESCE(SUM(quantity), 0) AS total FROM stock_movements "
        "WHERE po_id = ? AND material_id = ? AND movement_type = ?",
        (po_id, item["material_id"], MOVEMENT_GR),
    ).fetchone()["total"]
    if already + quantity > item["quantity"]:
        raise ValueError(
            f"PO {po_id} item {item_no}: ordered {item['quantity']}, "
            f"already received {already}, cannot receive {quantity} more"
        )

    try:
        cur = conn.execute(
            "INSERT INTO stock_movements "
            "(movement_type, material_id, storage_location_id, quantity, po_id) "
            "VALUES (?, ?, ?, ?, ?)",
            (MOVEMENT_GR, item["material_id"], storage_location_id, quantity, po_id),
        )
        conn.execute(
            "INSERT INTO stock (material_id, storage_location_id, quantity) "
            "VALUES (?, ?, ?) "
            "ON CONFLICT (material_id, storage_location_id) "
            "DO UPDATE SET quantity = quantity + excluded.quantity",
            (item["material_id"], storage_location_id, quantity),
        )
        new_total = already + quantity
        status = "RECEIVED" if new_total == item["quantity"] else "PARTIAL"
        conn.execute(
            "UPDATE purchase_order_items SET status = ? WHERE id = ?",
            (status, item["id"]),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return cur.lastrowid


def stock_of(conn, material_id, storage_location_id):
    """Return the current stock of a material in a storage location."""
    row = conn.execute(
        "SELECT quantity FROM stock WHERE material_id = ? AND storage_location_id = ?",
        (material_id, storage_location_id),
    ).fetchone()
    return row["quantity"] if row else 0
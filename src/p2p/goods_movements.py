"""Goods receipts per PO line with stock ledger (SAP MIGO, movement 101)."""
from src.p2p.accounting import GR_IR, INVENTORY, add_entry, ensure_accounts

MOVEMENT_GR = "101"


def received_of(conn, po_item_id):
    """Return the total quantity received so far for one PO line."""
    return conn.execute(
        "SELECT COALESCE(SUM(quantity), 0) AS total FROM stock_movements "
        "WHERE po_item_id = ? AND movement_type = ?",
        (po_item_id, MOVEMENT_GR),
    ).fetchone()["total"]


def post_gr_item(conn, po_id, item_no, storage_location_id, quantity):
    """Receive goods for one PO line and return the movement id.

    Also posts Dr Inventory / Cr GR/IR for quantity x PO line price.
    """
    if quantity <= 0:
        raise ValueError("Received quantity must be greater than 0")

    item = conn.execute(
        "SELECT id, material_id, plant_id, quantity, unit_price "
        "FROM purchase_order_items WHERE po_id = ? AND item_no = ?",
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

    already = received_of(conn, item["id"])
    if already + quantity > item["quantity"]:
        raise ValueError(
            f"PO {po_id} item {item_no}: ordered {item['quantity']}, "
            f"already received {already}, cannot receive {quantity} more"
        )

    ensure_accounts(conn)
    value = round(quantity * item["unit_price"], 2)

    try:
        cur = conn.execute(
            "INSERT INTO stock_movements "
            "(movement_type, material_id, storage_location_id, quantity, "
            "po_id, po_item_id) VALUES (?, ?, ?, ?, ?, ?)",
            (
                MOVEMENT_GR,
                item["material_id"],
                storage_location_id,
                quantity,
                po_id,
                item["id"],
            ),
        )
        movement_id = cur.lastrowid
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
        if value > 0:
            add_entry(
                conn,
                f"GR PO {po_id} item {item_no}",
                [(INVENTORY, value, 0), (GR_IR, 0, value)],
                po_id=po_id,
                movement_id=movement_id,
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return movement_id


def stock_of(conn, material_id, storage_location_id):
    """Return the current stock of a material in a storage location."""
    row = conn.execute(
        "SELECT quantity FROM stock WHERE material_id = ? AND storage_location_id = ?",
        (material_id, storage_location_id),
    ).fetchone()
    return row["quantity"] if row else 0
"""Purchase requisitions (SAP ME51N) and their approval."""


def create_pr(conn, material_id, quantity, requester):
    """Create a requisition with status OPEN and return its id."""
    cur = conn.execute(
        "INSERT INTO purchase_requisitions (material_id, quantity, requester) "
        "VALUES (?, ?, ?)",
        (material_id, quantity, requester),
    )
    conn.commit()
    return cur.lastrowid


def approve_pr(conn, pr_id):
    """Approve an OPEN requisition and return the new status."""
    row = conn.execute(
        "SELECT status FROM purchase_requisitions WHERE id = ?", (pr_id,)
    ).fetchone()
    if row is None:
        raise ValueError(f"Requisition {pr_id} does not exist")
    if row["status"] != "OPEN":
        raise ValueError(
            f"Requisition {pr_id} is {row['status']}, only OPEN can be approved"
        )
    conn.execute(
        "UPDATE purchase_requisitions SET status = 'APPROVED' WHERE id = ?",
        (pr_id,),
    )
    conn.commit()
    return "APPROVED"
"""Double-entry accounting: accounts and balanced journal entries."""

INVENTORY = "1300"
GR_IR = "2100"
VENDOR = "2000"
PRICE_VARIANCE = "5100"

DEFAULT_ACCOUNTS = [
    (INVENTORY, "Inventory"),
    (GR_IR, "GR/IR clearing"),
    (VENDOR, "Vendor payable"),
    (PRICE_VARIANCE, "Purchase price variance"),
]


def ensure_accounts(conn):
    """Create the default accounts if they do not exist."""
    for code, name in DEFAULT_ACCOUNTS:
        conn.execute(
            "INSERT OR IGNORE INTO accounts (code, name) VALUES (?, ?)",
            (code, name),
        )
    conn.commit()


def add_entry(conn, description, lines, po_id=None, movement_id=None):
    """Write a journal entry WITHOUT committing, and return its id.

    lines is a list of (account_code, debit, credit).
    Total debits must equal total credits.
    The caller commits or rolls back.
    """
    if not lines:
        raise ValueError("An entry needs at least one line")
    for _, debit, credit in lines:
        if debit < 0 or credit < 0:
            raise ValueError("Debit and credit cannot be negative")
        if debit > 0 and credit > 0:
            raise ValueError("A line cannot have both debit and credit")
    total_debit = round(sum(line[1] for line in lines), 2)
    total_credit = round(sum(line[2] for line in lines), 2)
    if total_debit != total_credit:
        raise ValueError(
            f"Entry not balanced: debit {total_debit}, credit {total_credit}"
        )
    cur = conn.execute(
        "INSERT INTO journal_entries (description, po_id, movement_id) "
        "VALUES (?, ?, ?)",
        (description, po_id, movement_id),
    )
    entry_id = cur.lastrowid
    for account_code, debit, credit in lines:
        conn.execute(
            "INSERT INTO journal_lines (entry_id, account_code, debit, credit) "
            "VALUES (?, ?, ?, ?)",
            (entry_id, account_code, debit, credit),
        )
    return entry_id


def post_entry(conn, description, lines, po_id=None, movement_id=None):
    """Post a journal entry on its own and return its id."""
    try:
        entry_id = add_entry(conn, description, lines, po_id, movement_id)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return entry_id


def account_balance(conn, account_code):
    """Return debit minus credit for an account."""
    row = conn.execute(
        "SELECT COALESCE(SUM(debit), 0) - COALESCE(SUM(credit), 0) AS bal "
        "FROM journal_lines WHERE account_code = ?",
        (account_code,),
    ).fetchone()
    return round(row["bal"], 2)
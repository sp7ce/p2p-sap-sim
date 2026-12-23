"""Tests for double-entry accounting and goods receipt postings."""
import pytest

from src.p2p.accounting import (
    GR_IR,
    INVENTORY,
    account_balance,
    ensure_accounts,
    post_entry,
)
from src.p2p.db import get_connection, init_db
from src.p2p.goods_movements import post_gr_item
from src.p2p.masterdata import (
    add_material,
    add_plant,
    add_storage_location,
    add_vendor,
)
from src.p2p.orders import create_po_multi


@pytest.fixture
def conn():
    connection = get_connection(":memory:")
    init_db(connection)
    yield connection
    connection.close()


@pytest.fixture
def base(conn):
    plant = add_plant(conn, "1000", "Casablanca Plant")
    return {
        "vendor": add_vendor(conn, "ACME"),
        "plant": plant,
        "loc": add_storage_location(conn, plant, "0001", "Warehouse A"),
        "bolt": add_material(conn, "Bolt", "EA", 2.5),
    }


def make_po(conn, base, quantity=10, price=2.5):
    return create_po_multi(
        conn, base["vendor"], [(base["bolt"], base["plant"], quantity, price)]
    )


def test_unbalanced_entry_is_rejected(conn):
    ensure_accounts(conn)
    with pytest.raises(ValueError):
        post_entry(conn, "bad", [(INVENTORY, 10.0, 0), (GR_IR, 0, 9.0)])
    count = conn.execute("SELECT COUNT(*) AS n FROM journal_entries").fetchone()["n"]
    assert count == 0


def test_line_with_debit_and_credit_is_rejected(conn):
    ensure_accounts(conn)
    with pytest.raises(ValueError):
        post_entry(conn, "bad", [(INVENTORY, 5.0, 5.0)])


def test_gr_posts_inventory_and_gr_ir(conn, base):
    po = make_po(conn, base)
    post_gr_item(conn, po, 10, base["loc"], 10)
    assert account_balance(conn, INVENTORY) == 25.0
    assert account_balance(conn, GR_IR) == -25.0


def test_partial_receipts_post_two_entries(conn, base):
    po = make_po(conn, base)
    post_gr_item(conn, po, 10, base["loc"], 4)
    post_gr_item(conn, po, 10, base["loc"], 6)
    count = conn.execute("SELECT COUNT(*) AS n FROM journal_entries").fetchone()["n"]
    assert count == 2
    assert account_balance(conn, INVENTORY) == 25.0


def test_every_entry_balances(conn, base):
    po = make_po(conn, base)
    post_gr_item(conn, po, 10, base["loc"], 3)
    post_gr_item(conn, po, 10, base["loc"], 7)
    rows = conn.execute(
        "SELECT entry_id, ROUND(SUM(debit), 2) AS d, ROUND(SUM(credit), 2) AS c "
        "FROM journal_lines GROUP BY entry_id"
    ).fetchall()
    assert len(rows) == 2
    assert all(row["d"] == row["c"] for row in rows)


def test_failed_receipt_posts_nothing(conn, base):
    po = make_po(conn, base)
    with pytest.raises(ValueError):
        post_gr_item(conn, po, 10, base["loc"], 11)
    count = conn.execute("SELECT COUNT(*) AS n FROM journal_entries").fetchone()["n"]
    assert count == 0
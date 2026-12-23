"""Tests for multi-line purchase orders."""
import pytest

from src.p2p.db import get_connection, init_db
from src.p2p.masterdata import add_material, add_plant, add_vendor
from src.p2p.orders import create_po_multi


@pytest.fixture
def conn():
    connection = get_connection(":memory:")
    init_db(connection)
    yield connection
    connection.close()


@pytest.fixture
def base(conn):
    return {
        "vendor": add_vendor(conn, "ACME"),
        "plant": add_plant(conn, "1000", "Casablanca Plant"),
        "bolt": add_material(conn, "Bolt", "EA", 2.5),
        "nut": add_material(conn, "Nut", "EA", 1.0),
    }


def test_three_lines_numbered_10_20_30(conn, base):
    items = [
        (base["bolt"], base["plant"], 10, 2.5),
        (base["nut"], base["plant"], 20, 1.0),
        (base["bolt"], base["plant"], 5, 2.5),
    ]
    po_id = create_po_multi(conn, base["vendor"], items)
    rows = conn.execute(
        "SELECT item_no FROM purchase_order_items WHERE po_id = ? ORDER BY item_no",
        (po_id,),
    ).fetchall()
    assert [r["item_no"] for r in rows] == [10, 20, 30]


def test_po_without_lines_is_rejected(conn, base):
    with pytest.raises(ValueError):
        create_po_multi(conn, base["vendor"], [])


def test_bad_quantity_creates_nothing(conn, base):
    items = [
        (base["bolt"], base["plant"], 10, 2.5),
        (base["nut"], base["plant"], 0, 1.0),
    ]
    with pytest.raises(ValueError):
        create_po_multi(conn, base["vendor"], items)
    count = conn.execute("SELECT COUNT(*) AS n FROM purchase_orders").fetchone()["n"]
    assert count == 0
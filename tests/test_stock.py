"""Tests for goods receipts per PO line and the stock ledger."""
import pytest

from src.p2p.db import get_connection, init_db
from src.p2p.goods_movements import post_gr_item, stock_of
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
    vendor = add_vendor(conn, "ACME")
    plant = add_plant(conn, "1000", "Casablanca Plant")
    other_plant = add_plant(conn, "2000", "Rabat Plant")
    return {
        "plant": plant,
        "loc": add_storage_location(conn, plant, "0001", "Warehouse A"),
        "other_loc": add_storage_location(conn, other_plant, "0001", "Warehouse B"),
        "bolt": add_material(conn, "Bolt", "EA", 2.5),
        "po": None,
        "vendor": vendor,
    }


def make_po(conn, base, quantity=10):
    return create_po_multi(
        conn, base["vendor"], [(base["bolt"], base["plant"], quantity, 2.5)]
    )


def item_status(conn, po_id):
    return conn.execute(
        "SELECT status FROM purchase_order_items WHERE po_id = ?", (po_id,)
    ).fetchone()["status"]


def test_receipt_adds_stock(conn, base):
    po = make_po(conn, base)
    post_gr_item(conn, po, 10, base["loc"], 10)
    assert stock_of(conn, base["bolt"], base["loc"]) == 10


def test_two_partial_receipts_close_the_line(conn, base):
    po = make_po(conn, base)
    post_gr_item(conn, po, 10, base["loc"], 4)
    assert item_status(conn, po) == "PARTIAL"
    post_gr_item(conn, po, 10, base["loc"], 6)
    assert item_status(conn, po) == "RECEIVED"
    assert stock_of(conn, base["bolt"], base["loc"]) == 10


def test_cannot_receive_more_than_ordered(conn, base):
    po = make_po(conn, base)
    post_gr_item(conn, po, 10, base["loc"], 8)
    with pytest.raises(ValueError):
        post_gr_item(conn, po, 10, base["loc"], 3)
    assert stock_of(conn, base["bolt"], base["loc"]) == 8


def test_wrong_plant_is_rejected(conn, base):
    po = make_po(conn, base)
    with pytest.raises(ValueError):
        post_gr_item(conn, po, 10, base["other_loc"], 5)


def test_unknown_item_is_rejected(conn, base):
    po = make_po(conn, base)
    with pytest.raises(ValueError):
        post_gr_item(conn, po, 20, base["loc"], 5)
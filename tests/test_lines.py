"""Tests for per-line tracking and PO status."""
import pytest

from src.p2p.db import get_connection, init_db
from src.p2p.goods_movements import post_gr_item, received_of
from src.p2p.masterdata import (
    add_material,
    add_plant,
    add_storage_location,
    add_vendor,
)
from src.p2p.orders import create_po_multi
from src.p2p.po_status import refresh_po_status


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


def two_bolt_lines(conn, base):
    return create_po_multi(
        conn,
        base["vendor"],
        [
            (base["bolt"], base["plant"], 10, 2.5),
            (base["bolt"], base["plant"], 5, 2.5),
        ],
    )


def item_id(conn, po_id, item_no):
    return conn.execute(
        "SELECT id FROM purchase_order_items WHERE po_id = ? AND item_no = ?",
        (po_id, item_no),
    ).fetchone()["id"]


def test_same_material_lines_count_separately(conn, base):
    po = two_bolt_lines(conn, base)
    post_gr_item(conn, po, 10, base["loc"], 10)
    post_gr_item(conn, po, 20, base["loc"], 5)
    assert received_of(conn, item_id(conn, po, 10)) == 10
    assert received_of(conn, item_id(conn, po, 20)) == 5


def test_line_10_cannot_borrow_from_line_20(conn, base):
    po = two_bolt_lines(conn, base)
    post_gr_item(conn, po, 20, base["loc"], 5)
    with pytest.raises(ValueError):
        post_gr_item(conn, po, 10, base["loc"], 11)


def test_po_status_open_partial_received(conn, base):
    po = two_bolt_lines(conn, base)
    assert refresh_po_status(conn, po) == "OPEN"
    post_gr_item(conn, po, 10, base["loc"], 10)
    assert refresh_po_status(conn, po) == "PARTIAL"
    post_gr_item(conn, po, 20, base["loc"], 5)
    assert refresh_po_status(conn, po) == "RECEIVED"


def test_po_without_lines_is_rejected(conn, base):
    with pytest.raises(ValueError):
        refresh_po_status(conn, 999)
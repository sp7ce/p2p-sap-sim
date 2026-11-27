"""Tests for the invoice 3-way match."""
import pytest

from src.p2p.db import get_connection, init_db
from src.p2p.invoices import post_invoice, three_way_match
from src.p2p.masterdata import add_material, add_vendor
from src.p2p.orders import create_po
from src.p2p.receipts import post_gr
from src.p2p.requisitions import approve_pr, create_pr


@pytest.fixture
def conn():
    connection = get_connection(":memory:")
    init_db(connection)
    yield connection
    connection.close()


def make_po(conn, quantity=10, price=2.5):
    vendor_id = add_vendor(conn, "ACME")
    material_id = add_material(conn, "Bolt", "EA", price)
    pr_id = create_pr(conn, material_id, quantity, "Yassine")
    approve_pr(conn, pr_id)
    return create_po(conn, pr_id, vendor_id)


def test_match_ok(conn):
    po_id = make_po(conn)
    post_gr(conn, po_id, 10)
    _, status = post_invoice(conn, po_id, 10, 2.5)
    assert status == "MATCHED"


def test_price_too_high(conn):
    po_id = make_po(conn)
    post_gr(conn, po_id, 10)
    _, status = post_invoice(conn, po_id, 10, 3.0)
    assert status == "BLOCKED_PRICE"


def test_invoice_more_than_received(conn):
    po_id = make_po(conn)
    post_gr(conn, po_id, 5)
    _, status = post_invoice(conn, po_id, 10, 2.5)
    assert status == "BLOCKED_QTY"


def test_invoice_without_receipt(conn):
    po_id = make_po(conn)
    _, status = post_invoice(conn, po_id, 10, 2.5)
    assert status == "BLOCKED_QTY"


def test_three_way_match_function():
    assert three_way_match(10, 2.5, 10, 10, 2.5) == "MATCHED"
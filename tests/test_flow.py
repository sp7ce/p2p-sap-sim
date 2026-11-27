"""Tests for the full Procure-to-Pay flow."""
import pytest

from src.p2p.db import get_connection, init_db
from src.p2p.masterdata import add_material, add_vendor
from src.p2p.orders import create_po
from src.p2p.receipts import post_gr
from src.p2p.requisitions import approve_pr, create_pr
from src.p2p.seed import seed_demo


@pytest.fixture
def conn():
    connection = get_connection(":memory:")
    init_db(connection)
    yield connection
    connection.close()


def test_demo_cycle_is_matched(conn):
    result = seed_demo(conn)
    assert result["match_status"] == "MATCHED"


def test_po_needs_approved_pr(conn):
    vendor_id = add_vendor(conn, "ACME")
    material_id = add_material(conn, "Bolt", "EA", 2.5)
    pr_id = create_pr(conn, material_id, 10, "Yassine")
    with pytest.raises(ValueError):
        create_po(conn, pr_id, vendor_id)


def test_cannot_receive_more_than_ordered(conn):
    vendor_id = add_vendor(conn, "ACME")
    material_id = add_material(conn, "Bolt", "EA", 2.5)
    pr_id = create_pr(conn, material_id, 10, "Yassine")
    approve_pr(conn, pr_id)
    po_id = create_po(conn, pr_id, vendor_id)
    with pytest.raises(ValueError):
        post_gr(conn, po_id, 11)
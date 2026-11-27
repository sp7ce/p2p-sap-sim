"""Seed data: one full demo cycle of Procure-to-Pay."""
from src.p2p.invoices import post_invoice
from src.p2p.masterdata import add_material, add_vendor
from src.p2p.orders import create_po
from src.p2p.receipts import post_gr
from src.p2p.requisitions import approve_pr, create_pr


def seed_demo(conn):
    """Run one full cycle and return the ids as a dictionary."""
    vendor_id = add_vendor(conn, "ACME Fasteners")
    material_id = add_material(conn, "Steel bolt M8", "EA", 2.5)
    pr_id = create_pr(conn, material_id, 100, "Yassine")
    approve_pr(conn, pr_id)
    po_id = create_po(conn, pr_id, vendor_id)
    gr_id = post_gr(conn, po_id, 100)
    invoice_id, match_status = post_invoice(conn, po_id, 100, 2.5)
    return {
        "vendor_id": vendor_id,
        "material_id": material_id,
        "pr_id": pr_id,
        "po_id": po_id,
        "gr_id": gr_id,
        "invoice_id": invoice_id,
        "match_status": match_status,
    }
"""Command line interface for the P2P simulator."""
import argparse
import sqlite3
import sys

from src.p2p.db import get_connection, init_db
from src.p2p.invoices import post_invoice
from src.p2p.masterdata import add_material, add_vendor
from src.p2p.orders import create_po
from src.p2p.receipts import post_gr
from src.p2p.requisitions import approve_pr, create_pr
from src.p2p.seed import seed_demo

TABLES = [
    "vendors",
    "materials",
    "purchase_requisitions",
    "purchase_orders",
    "goods_receipts",
    "invoices",
]


def build_parser():
    parser = argparse.ArgumentParser(prog="p2p", description="SAP MM P2P simulator")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="create the database tables")
    sub.add_parser("seed", help="load one full demo cycle")
    sub.add_parser("show", help="print all tables")

    p = sub.add_parser("add-vendor", help="add a vendor")
    p.add_argument("name")

    p = sub.add_parser("add-material", help="add a material")
    p.add_argument("description")
    p.add_argument("unit")
    p.add_argument("price", type=float)

    p = sub.add_parser("pr-create", help="ME51N: create a requisition")
    p.add_argument("material_id", type=int)
    p.add_argument("quantity", type=int)
    p.add_argument("requester")

    p = sub.add_parser("pr-approve", help="approve a requisition")
    p.add_argument("pr_id", type=int)

    p = sub.add_parser("po-create", help="ME21N: create a purchase order")
    p.add_argument("pr_id", type=int)
    p.add_argument("vendor_id", type=int)

    p = sub.add_parser("gr-post", help="MIGO: post a goods receipt")
    p.add_argument("po_id", type=int)
    p.add_argument("quantity", type=int)

    p = sub.add_parser("invoice-post", help="MIRO: post an invoice")
    p.add_argument("po_id", type=int)
    p.add_argument("quantity", type=int)
    p.add_argument("unit_price", type=float)

    return parser


def show_all(conn):
    for table in TABLES:
        print(f"--- {table} ---")
        rows = conn.execute(f"SELECT * FROM {table}").fetchall()
        if not rows:
            print("(empty)")
        for row in rows:
            print(dict(row))


def run(args, conn):
    if args.command == "init":
        print("Database ready.")
    elif args.command == "seed":
        print(seed_demo(conn))
    elif args.command == "show":
        show_all(conn)
    elif args.command == "add-vendor":
        print("Vendor id:", add_vendor(conn, args.name))
    elif args.command == "add-material":
        print("Material id:", add_material(conn, args.description, args.unit, args.price))
    elif args.command == "pr-create":
        print("PR id:", create_pr(conn, args.material_id, args.quantity, args.requester))
    elif args.command == "pr-approve":
        print("PR status:", approve_pr(conn, args.pr_id))
    elif args.command == "po-create":
        print("PO id:", create_po(conn, args.pr_id, args.vendor_id))
    elif args.command == "gr-post":
        print("GR id:", post_gr(conn, args.po_id, args.quantity))
    elif args.command == "invoice-post":
        invoice_id, status = post_invoice(
            conn, args.po_id, args.quantity, args.unit_price
        )
        print(f"Invoice id: {invoice_id}, match: {status}")


def main(argv=None):
    args = build_parser().parse_args(argv)
    conn = get_connection()
    try:
        init_db(conn)
        run(args, conn)
    except (ValueError, sqlite3.Error) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
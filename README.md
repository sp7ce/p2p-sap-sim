# SAP MM Procure-to-Pay Simulator

A simplified simulator of the SAP MM Procure-to-Pay flow, in Python and SQLite.

Flow: Purchase Requisition -> Approval -> Purchase Order -> Goods Receipt -> Invoice with 3-way match.

## Mapping to SAP

- ME51N (Create Purchase Requisition): `pr-create` and `pr-approve`, in `src/p2p/requisitions.py`
- ME21N (Create Purchase Order): `po-create`, in `src/p2p/orders.py`
- MIGO (Goods Receipt): `gr-post`, in `src/p2p/receipts.py`
- MIRO (Invoice Verification): `invoice-post`, in `src/p2p/invoices.py`

## Business rules

- A PO can only be created from an APPROVED requisition.
- A goods receipt can be partial, but the total cannot exceed the PO quantity.
- The 3-way match compares PO, goods receipt and invoice.
- Status MATCHED: quantity and price agree (price tolerance 0.01).
- Status BLOCKED_QTY: invoiced quantity is higher than received or ordered.
- Status BLOCKED_PRICE: invoice price differs from the PO price.

## Setup (Windows, PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install pytest
```

## Usage

```powershell
python -m src.p2p.cli init
python -m src.p2p.cli seed
python -m src.p2p.cli show
```

Manual cycle:

```powershell
python -m src.p2p.cli add-vendor "ACME"
python -m src.p2p.cli add-material "Bolt" EA 2.5
python -m src.p2p.cli pr-create 1 10 Yassine
python -m src.p2p.cli pr-approve 1
python -m src.p2p.cli po-create 1 1
python -m src.p2p.cli gr-post 1 10
python -m src.p2p.cli invoice-post 1 10 2.5
```

## Tests

```powershell
python -m pytest
```

## Simplifications

This is a learning project. It has no plants, storage locations, stock ledger, tax, currencies, approval levels or accounting documents. Real SAP has all of these.
# Personal Finance Application Blueprint

This repository contains the institutional-grade architecture blueprint for a comprehensive, local-first, zero-based personal finance application.

## Files Included

*   `schema.sql`: A production-ready, fully normalized SQLite database schema supporting zero-based budgeting, multi-account tracking, and automated log tracing. All monetary amounts are stored in minor currency units (paise) to prevent floating-point errors.
*   `ingestion_engine.py`: A robust Python script that uses advanced regex to parse incoming UPI transaction notification texts (handling formats from SBI, HDFC, and ICICI). It also features an automated Payee Mapping & Auto-Categorization Engine.
*   `ledger_state_machine.md`: Documentation explaining the exact data engineering workflow for processing automated transactions into the ledger (handling Pending, Cleared, and Reconciled states).

## Prerequisites

*   Python 3.x
*   SQLite3

## How to Run

### 1. Database Setup

You can initialize an in-memory SQLite database and test the schema using the `sqlite3` CLI:

```bash
sqlite3 finance_app.db < schema.sql
```

This will create a new file called `finance_app.db` containing the configured tables.

### 2. Running the Ingestion Engine

The Python ingestion engine includes a verification execution block with mock SMS log data. To run it:

```bash
python ingestion_engine.py
```

This will process the mock logs through the regex pipeline, outputting the categorized transaction results as formatted JSON to your console.

### 3. Ledger State Transitions

Read through the `ledger_state_machine.md` file for architectural details on how the system computes "Working" vs. "Cleared" balances and reconciles against bank statements.
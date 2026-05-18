# The Ledger State Transition Machine

This document explains the data engineering workflow for processing an automated transaction into the ledger without breaking the local budget balance.

## Ingestion Lifecycle & Balance Computations

```
[Raw Notification Received]
             │
             ▼
 ┌───────────────────────┐
 │ Create Ingestion Log  │ ──► (Status: 'unparsed' / 'failed')
 └───────────────────────┘
             │ (If Regex Matches)
             ▼
 ┌───────────────────────┐
 │  Insert Transaction   │ ──► (Status: 'pending', Category: 'auto_assigned')
 └───────────────────────┘
             │
             ├─────────────────────────────────────────┐
             ▼                                         ▼
   [UI Calculation Metrics]                  [Envelope Budget Calculations]
   • Cleared Balance = Unchanged             • Activity Math: No immediate budget deduction.
   • Working Balance = Updates instantly.    • Displayed as an outstanding verification alert.
             │
             ▼ (User clicks "Approve / Recategorize")
 ┌───────────────────────┐
 │  Commit Transaction   │ ──► (Status: 'cleared')
 └───────────────────────┘
             │
             ├─────────────────────────────────────────┐
             ▼                                         ▼
   [UI Calculation Metrics]                  [Envelope Budget Calculations]
   • Cleared Balance = Updates instantly.     • Activity Math: Deducts from allocated budget.
   • Working Balance = Cleared Balance        • Metric: Balance = Budgeted + Carryover - Activity
```

### 1. State 1: Ingested & Unresolved (status = 'pending')

**Ledger Treatment**: When a transaction has a status of pending, its values are kept out of your official, cleared accounting balances.

**UI Calculation Rule**:
$$ \text{Cleared Balance} = \sum \text{amount\_paise} \quad \text{where status} \in (\text{'cleared'}, \text{'reconciled'}) $$
$$ \text{Working Balance} = \text{Cleared Balance} + \sum \text{amount\_paise} \quad \text{where status} = \text{'pending'} $$

**Envelope Impact**: In zero-based budgeting, pending items do not alter category envelope calculations. They appear as a warning badge on the UI, urging the user to approve or re-route them.

### 2. State 2: User Verification / Cleared (status = 'cleared')

**Ledger Treatment**: The user verifies the category routing. The transaction status updates to cleared.

**Envelope Impact**: The transaction now directly changes the category's available budget for that month.

**Monthly Envelope Calculation Rule**:
$$ \text{Available Balance} = \text{Budgeted Allocations} + \text{Carryover From Previous Month} + \text{Month Activity (Inflows/Outflows)} $$

Where $\text{Month Activity}$ is the sum of all cleared or reconciled transaction amounts mapped to that category code during the current calendar month.

### 3. State 3: Reconciliation Engine Strategy

Periodically, the system parses an official bank SMS containing your current balance (e.g., "Your clear bal for A/C XXXXX1234 as of 18-05-26 is Rs. 45,200.00"). The system must reconcile the computed SQLite account balances against the official balance statement.

```python
def execute_reconciliation(database_connection, account_id: str, statement_balance_paise: int):
    """
    Validates internal SQLite ledger totals against absolute bank values.
    Calculates discrepancies to determine audit states.
    """
    # 1. Compute internal sum of cleared/reconciled positions
    query = """
        SELECT COALESCE(SUM(amount_paise), 0) as computed_balance
        FROM transactions
        WHERE account_id = ? AND status IN ('cleared', 'reconciled')
    """
    cursor = database_connection.cursor()
    cursor.execute(query, (account_id,))
    # For a real sqlite3 cursor with row_factory = sqlite3.Row
    computed_balance_paise = cursor.fetchone()['computed_balance']

    # 2. Check for balance mismatch
    discrepancy = statement_balance_paise - computed_balance_paise

    if discrepancy == 0:
        # Match confirmed. Promote 'cleared' records to 'reconciled'
        cursor.execute("""
            UPDATE transactions
            SET status = 'reconciled'
            WHERE account_id = ? AND status = 'cleared'
        """, (account_id,))
        database_connection.commit()
        return {"status": "success", "discrepancy_paise": 0}
    else:
        # Data gap found. Flag missing entries for manual intervention
        return {
            "status": "mismatch_detected",
            "discrepancy_paise": discrepancy,
            "msg": "Internal ledger does not match bank records. Missing transactions or drift detected."
        }
```

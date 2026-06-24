-- Enable Foreign Key constraints in SQLite session
PRAGMA foreign_keys = ON;

-- 1. ACCOUNTS TABLE
-- Tracks financial institutions, types, and current reconcilable balances.
CREATE TABLE IF NOT EXISTS accounts (
    id TEXT PRIMARY KEY,                       -- UUID or short unique string
    name TEXT NOT NULL,                        -- e.g., "HDFC Salary Account"
    type TEXT NOT NULL CHECK(type IN ('checking', 'savings', 'credit_card', 'off_budget')),
    balance_paise INTEGER NOT NULL DEFAULT 0,  -- Account balance tracked as an integer
    is_closed INTEGER NOT NULL DEFAULT 0 CHECK(is_closed IN (0, 1)),
    created_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now'))
);

-- 2. CATEGORY GROUPS TABLE
-- Highest level grouping for envelope budgeting (e.g., "Fixed Obligations", "Variable Expenses")
CREATE TABLE IF NOT EXISTS category_groups (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    sort_order INTEGER NOT NULL DEFAULT 0
);

-- 3. CATEGORIES TABLE
-- Discrete spending buckets/envelopes linked to groups
CREATE TABLE IF NOT EXISTS categories (
    id TEXT PRIMARY KEY,
    group_id TEXT NOT NULL,
    name TEXT NOT NULL,
    is_hidden INTEGER NOT NULL DEFAULT 0 CHECK(is_hidden IN (0, 1)),
    FOREIGN KEY (group_id) REFERENCES category_groups(id) ON DELETE CASCADE,
    UNIQUE(group_id, name)
);

-- 4. MONTHLY BUDGET ALLOCATIONS
-- Dictates the physical movement of money into category envelopes per calendar month
CREATE TABLE IF NOT EXISTS budgets (
    id TEXT PRIMARY KEY,                       -- Format: "YYYY-MM:category_id"
    month TEXT NOT NULL,                       -- Format: "YYYY-MM"
    category_id TEXT NOT NULL,
    allocated_paise INTEGER NOT NULL DEFAULT 0,-- Amount manually assigned to this bucket
    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE,
    UNIQUE(month, category_id)
);

-- 5. RAW INGESTION LOGS
-- Audit trail tracking the lifecycle of unstructured incoming notifications prior to ledger commitment
CREATE TABLE IF NOT EXISTS raw_ingestion_logs (
    id TEXT PRIMARY KEY,
    raw_payload TEXT NOT NULL,                 -- Masked text content from SMS/Notification (PII removed)
    received_timestamp INTEGER NOT NULL,       -- Unix epoch timestamp
    parsing_status TEXT NOT NULL CHECK(parsing_status IN ('unparsed', 'success', 'failed', 'assigned_manually')),
    regex_version_used TEXT DEFAULT 'v1.0',
    error_log TEXT                             -- Captures exception details if parsing status is 'failed'
);

-- 6. TRANSACTIONS TABLE
-- Double-entry compliant financial transaction ledger linked to ingestion trace logs
CREATE TABLE IF NOT EXISTS transactions (
    id TEXT PRIMARY KEY,
    account_id TEXT NOT NULL,
    category_id TEXT,                          -- Can be NULL if transaction is 'pending' or 'off-budget'
    raw_log_id TEXT,                           -- Nullable trace to ingestion log if manually entered
    amount_paise INTEGER NOT NULL,             -- Negative for debits/outflow, positive for credits/inflow
    payee TEXT NOT NULL,                       -- Cleaned up Merchant name or VPA string
    notes TEXT,
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'cleared', 'reconciled')),
    transaction_date TEXT NOT NULL,            -- ISO8601 String format: "YYYY-MM-DD HH:MM:SS"
    created_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now')),
    FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE RESTRICT,
    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL,
    FOREIGN KEY (raw_log_id) REFERENCES raw_ingestion_logs(id) ON DELETE SET NULL
);

-- PERFORMANCE & INTEGRITY INDEXES
CREATE INDEX IF NOT EXISTS idx_transactions_account ON transactions(account_id);
CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(transaction_date);
CREATE INDEX IF NOT EXISTS idx_budgets_month ON budgets(month);
CREATE INDEX IF NOT EXISTS idx_raw_logs_status ON raw_ingestion_logs(parsing_status);

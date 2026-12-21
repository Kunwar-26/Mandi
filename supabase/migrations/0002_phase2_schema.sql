-- MANDI Phase 2 Schema: 3-Way Matching, Dynamic Recipe Costing, and GPO Pools

-- 1. 3-Way PO-to-Invoice Matches
create table if not exists invoice_matches (
    id uuid primary key default gen_random_uuid(),
    outlet_id uuid not null references outlets(id) on delete cascade,
    purchase_order_id uuid references purchase_orders(id) on delete set null,
    invoice_id uuid references invoices(id) on delete set null,
    match_status text not null default 'matched'
        check (match_status in ('matched', 'discrepancy', 'approved')),
    total_po_amount numeric(12, 2) not null default 0,
    total_received_amount numeric(12, 2) not null default 0,
    total_invoiced_amount numeric(12, 2) not null default 0,
    variance_amount numeric(12, 2) not null default 0,
    discrepancies_json jsonb not null default '[]'::jsonb,
    created_at timestamptz not null default now()
);

-- 2. Recipes (Menu dishes for dynamic costing)
create table if not exists recipes (
    id uuid primary key default gen_random_uuid(),
    outlet_id uuid not null references outlets(id) on delete cascade,
    dish_name text not null,
    category text not null default 'main',
    selling_price numeric(12, 2) not null,
    target_food_cost_pct numeric(5, 2) not null default 30.00,
    created_at timestamptz not null default now()
);

create table if not exists recipe_ingredients (
    id uuid primary key default gen_random_uuid(),
    recipe_id uuid not null references recipes(id) on delete cascade,
    canonical_ingredient_id uuid references canonical_ingredients(id) on delete set null,
    ingredient_name text not null,
    qty_per_dish numeric(12, 4) not null,
    unit text not null check (unit in ('kg', 'L', 'pcs'))
);

-- 3. Neighborhood Group Purchasing (GPO) Pools
create table if not exists gpo_pools (
    id uuid primary key default gen_random_uuid(),
    city text not null,
    neighborhood text not null,
    ingredient_name text not null,
    unit text not null check (unit in ('kg', 'L', 'pcs')),
    target_bulk_qty numeric(12, 2) not null,
    committed_qty numeric(12, 2) not null default 0,
    market_unit_price numeric(12, 2) not null,
    pooled_unit_price numeric(12, 2) not null,
    closes_at timestamptz,
    status text not null default 'open' check (status in ('open', 'locked', 'fulfilled')),
    created_at timestamptz not null default now()
);

create table if not exists gpo_commitments (
    id uuid primary key default gen_random_uuid(),
    pool_id uuid not null references gpo_pools(id) on delete cascade,
    outlet_id uuid not null references outlets(id) on delete cascade,
    qty numeric(12, 2) not null,
    created_at timestamptz not null default now()
);

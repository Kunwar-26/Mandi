-- MANDI Phase 3 Schema: Shelf-Life Batches & Kitchen Waste Logs

create table if not exists stock_batches (
    id uuid primary key default gen_random_uuid(),
    outlet_id uuid not null references outlets(id) on delete cascade,
    ingredient_name text not null,
    qty_remaining numeric(12, 4) not null,
    unit text not null check (unit in ('kg', 'L', 'pcs')),
    received_date date not null default current_date,
    expiry_date date not null,
    created_at timestamptz not null default now()
);

create table if not exists waste_logs (
    id uuid primary key default gen_random_uuid(),
    outlet_id uuid not null references outlets(id) on delete cascade,
    ingredient_name text not null,
    wasted_qty numeric(12, 4) not null,
    unit text not null check (unit in ('kg', 'L', 'pcs')),
    reason text not null default 'spoilage',
    estimated_loss_inr numeric(12, 2) not null default 0,
    logged_at timestamptz not null default now()
);

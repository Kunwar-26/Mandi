-- MANDI Phase 0 Initial Schema (PostgreSQL / Supabase)

create extension if not exists "pgcrypto";

-- 1. Outlets (restaurants, cafes, bakeries, cloud kitchens)
create table if not exists outlets (
    id uuid primary key default gen_random_uuid(),
    name text not null,
    business_type text not null default 'restaurant',
    city text,
    phone text,
    created_at timestamptz not null default now()
);

-- 2. Vendors (owner's suppliers)
create table if not exists vendors (
    id uuid primary key default gen_random_uuid(),
    outlet_id uuid not null references outlets(id) on delete cascade,
    name text not null,
    phone text,
    whatsapp_number text,
    email text,
    gstin text,
    fssai_number text,
    payment_terms_days integer default 0,
    reliability_score numeric(3, 2) default 5.00,
    created_at timestamptz not null default now()
);

-- 3. Canonical Ingredients (standardized internal SKUs)
create table if not exists canonical_ingredients (
    id uuid primary key default gen_random_uuid(),
    name text not null unique,
    category text not null default 'general',
    base_unit text not null check (base_unit in ('kg', 'L', 'pcs')),
    created_at timestamptz not null default now()
);

-- 4. Vendor SKUs (maps messy vendor item names/local units to canonical ingredients)
create table if not exists vendor_skus (
    id uuid primary key default gen_random_uuid(),
    outlet_id uuid not null references outlets(id) on delete cascade,
    vendor_id uuid not null references vendors(id) on delete cascade,
    raw_name text not null,
    canonical_ingredient_id uuid references canonical_ingredients(id) on delete set null,
    pack_size numeric(12, 4),
    pack_unit text,
    base_quantity numeric(12, 4),
    hsn_code text,
    created_at timestamptz not null default now(),
    unique (vendor_id, raw_name)
);

-- 5. Invoices
create table if not exists invoices (
    id uuid primary key default gen_random_uuid(),
    outlet_id uuid not null references outlets(id) on delete cascade,
    vendor_id uuid references vendors(id) on delete set null,
    invoice_number text,
    invoice_date date,
    total_amount numeric(12, 2),
    currency text not null default 'INR',
    file_url text,
    status text not null default 'uploaded'
        check (status in ('uploaded', 'parsed', 'audited', 'matched', 'approved')),
    raw_ocr_json jsonb,
    created_at timestamptz not null default now()
);

-- 6. Invoice Line Items
create table if not exists invoice_line_items (
    id uuid primary key default gen_random_uuid(),
    invoice_id uuid not null references invoices(id) on delete cascade,
    vendor_sku_id uuid references vendor_skus(id) on delete set null,
    raw_description text not null,
    raw_qty numeric(12, 4),
    raw_unit text,
    unit_price numeric(12, 2),
    normalized_base_qty numeric(12, 4),
    normalized_unit_price numeric(12, 2),
    gst_rate numeric(5, 2),
    line_total numeric(12, 2),
    price_creep_pct numeric(6, 2),
    created_at timestamptz not null default now()
);

-- 7. Purchase Orders
create table if not exists purchase_orders (
    id uuid primary key default gen_random_uuid(),
    outlet_id uuid not null references outlets(id) on delete cascade,
    vendor_id uuid not null references vendors(id) on delete cascade,
    status text not null default 'draft'
        check (status in ('draft', 'sent', 'confirmed', 'received', 'cancelled')),
    channel text not null default 'whatsapp'
        check (channel in ('whatsapp', 'email')),
    total_estimated numeric(12, 2),
    sent_at timestamptz,
    confirmed_at timestamptz,
    created_at timestamptz not null default now()
);

-- 8. Price History (time-series table for price-creep detection & benchmarking)
create table if not exists price_history (
    id uuid primary key default gen_random_uuid(),
    outlet_id uuid not null references outlets(id) on delete cascade,
    vendor_id uuid references vendors(id) on delete set null,
    canonical_ingredient_id uuid not null references canonical_ingredients(id) on delete cascade,
    invoice_line_item_id uuid references invoice_line_items(id) on delete set null,
    unit_price_base numeric(12, 2) not null,
    recorded_at timestamptz not null default now()
);

create index if not exists idx_price_history_lookup
    on price_history (outlet_id, canonical_ingredient_id, recorded_at desc);

create index if not exists idx_invoices_outlet_date
    on invoices (outlet_id, invoice_date desc);

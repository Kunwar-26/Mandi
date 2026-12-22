-- MANDI Phase 5: WhatsApp Business Dispatch/Reply Automation & Multi-Outlet Spend Approvals

alter table outlets
    drop constraint if exists outlets_owner_user_id_key;

alter table outlets
    add column if not exists approval_threshold numeric(12, 2) not null default 10000;

alter table purchase_orders
    drop constraint if exists purchase_orders_status_check;

alter table purchase_orders
    add constraint purchase_orders_status_check
    check (status in ('draft', 'pending_approval', 'sent', 'confirmed', 'received', 'cancelled'));

alter table purchase_orders
    add column if not exists approved_by text,
    add column if not exists approved_at timestamptz,
    add column if not exists vendor_reply text,
    add column if not exists vendor_quoted_price numeric(12, 2);

create table if not exists whatsapp_messages (
    id uuid primary key default gen_random_uuid(),
    outlet_id uuid not null references outlets(id) on delete cascade,
    po_id uuid references purchase_orders(id) on delete set null,
    direction text not null check (direction in ('outbound', 'inbound')),
    phone_number text not null,
    message_text text not null,
    parsed_intent text,
    quoted_unit_price numeric(12, 2),
    delivery_eta text,
    created_at timestamptz not null default now()
);

create index if not exists idx_whatsapp_messages_outlet_created
    on whatsapp_messages (outlet_id, created_at desc);

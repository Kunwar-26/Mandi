-- MANDI Voice Stage 3: Call logs, transcripts & extracted quotes persistence

create table if not exists voice_calls (
    id uuid primary key default gen_random_uuid(),
    outlet_id uuid not null references outlets(id) on delete cascade,
    vendor_name text not null,
    to_number text,
    channel text not null default 'simulator' check (channel in ('simulator', 'twilio')),
    item text not null,
    qty numeric(12, 3) not null default 1,
    unit text not null default 'kg',
    target_price numeric(12, 2),
    walk_away_price numeric(12, 2),
    language text not null default 'Hinglish',
    status text not null default 'completed' check (status in ('initiated', 'in_progress', 'completed', 'failed')),
    twilio_call_sid text,
    quoted_unit_price numeric(12, 2),
    delivery_eta text,
    summary text,
    transcript jsonb not null default '[]'::jsonb,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index if not exists idx_voice_calls_outlet_created
    on voice_calls (outlet_id, created_at desc);

create index if not exists idx_voice_calls_sid
    on voice_calls (twilio_call_sid);

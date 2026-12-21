-- MANDI Phase 4: Multi-outlet owner isolation via Supabase Auth

alter table outlets
    add column if not exists owner_user_id uuid unique;

create index if not exists idx_outlets_owner_user_id
    on outlets (owner_user_id);

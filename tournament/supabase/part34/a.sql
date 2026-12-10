-- VS MODE (part 1 of 3): who's online, the two-seat rooms, and what passes between them. Touches only c4tb_vs_*.
create table if not exists public.c4tb_vs_seen (
  player_id uuid primary key references public.c4tb_players (id) on delete cascade,
  seen_at   timestamptz not null default now(),
  at        text not null default ''
);
create table if not exists public.c4tb_vs_rooms (
  id         uuid primary key default gen_random_uuid(),
  host_id    uuid not null references public.c4tb_players (id) on delete cascade,
  guest_id   uuid not null references public.c4tb_players (id) on delete cascade,
  game       text not null default '',
  money      text not null default 'real' check (money in ('real', 'free')),
  status     text not null default 'invited' check (status in ('invited', 'open', 'closed')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists c4tb_vs_rooms_guest on public.c4tb_vs_rooms (guest_id, status);
create index if not exists c4tb_vs_rooms_host on public.c4tb_vs_rooms (host_id, status);
create table if not exists public.c4tb_vs_msgs (
  id      bigserial primary key,
  room_id uuid not null references public.c4tb_vs_rooms (id) on delete cascade,
  from_id uuid not null,
  body    jsonb not null,
  at      timestamptz not null default now()
);
create index if not exists c4tb_vs_msgs_room on public.c4tb_vs_msgs (room_id, id);
alter table public.c4tb_vs_seen  enable row level security;
alter table public.c4tb_vs_rooms enable row level security;
alter table public.c4tb_vs_msgs  enable row level security;
revoke all on public.c4tb_vs_seen, public.c4tb_vs_rooms, public.c4tb_vs_msgs from anon, authenticated;

-- A room as one player sees it.
create or replace function public.c4tb_vs_view(r public.c4tb_vs_rooms, me uuid)
returns jsonb language sql stable security definer set search_path = public as $$
  select jsonb_build_object('room', r.id, 'status', r.status, 'game', r.game, 'money', r.money,
    'host', r.host_id = me,
    'other', (select name from c4tb_players where id = case when r.host_id = me then r.guest_id else r.host_id end))
$$;
revoke all on function public.c4tb_vs_view(public.c4tb_vs_rooms, uuid) from public, anon, authenticated;

-- Bleed Week, part 27: the bleed tops out at 2%; your bleed starts at your first login or 24 hours in;
-- and the total each player has bled is kept (bled_total) for the tournament box.

-- PART 1
-- Bleed Week: the bleed grows 0.1% for each hour in a row without a hand (1.1%, 1.2%, ...) but never past 2%.
create or replace function public.c4tb_bled(amount bigint, from_ts timestamptz, to_ts timestamptz, played_ts timestamptz, rate numeric, grow numeric)
returns bigint language sql immutable as $$
  select case when amount is null or amount <= 0 or rate <= 0 or from_ts is null or to_ts is null then amount else
    floor(amount * exp(coalesce((
      select sum(ln(greatest(0.000001, 1 - least(greatest(rate, 0.02), rate + grow * greatest(0, (t - 1) - lp)))))
        from generate_series(fh + 1, th) t), 0)))::bigint end
  from (select floor(extract(epoch from from_ts) / 3600)::bigint fh, floor(extract(epoch from to_ts) / 3600)::bigint th,
               floor(extract(epoch from coalesce(played_ts, from_ts)) / 3600)::bigint lp) x
$$;

-- PART 2
alter table public.c4tb_entries add column if not exists bled_total bigint not null default 0;

create or replace function public.c4tb_ensure(p_player uuid, p_week date, p_day date)
returns public.c4tb_entries language plpgsql security definer set search_path = public as $$
declare c public.c4tb_config; e public.c4tb_entries; b0 bigint; was bigint;
begin
  c := public.c4tb_cfg(p_week);
  -- a bleed week: your bleed starts the first time you log in, or 24 hours after the start, whichever comes first;
  -- joining after those 24 hours, the $5,000 has bled a flat 1% an hour since then
  b0 := case when c.bleed > 0 then public.c4tb_bled(c.start_cash, (p_week::timestamp at time zone c.tz) + interval '24 hours', now(), now(), c.bleed, 0) else c.start_cash end;
  insert into public.c4tb_entries (player_id, week, cash, day, bled_at, played_at, bled_total)
    values (p_player, p_week, b0, p_day, now(), now(), c.start_cash - b0)
    on conflict (player_id, week) do nothing;
  select * into e from public.c4tb_entries where player_id = p_player and week = p_week;
  if c.bleed > 0 and not e.is_out and e.bled_at is not null and date_trunc('hour', now()) > date_trunc('hour', e.bled_at) then
    was := e.cash;
    e.cash := public.c4tb_bled(e.cash, e.bled_at, now(), e.played_at, c.bleed, c.bleed_grow);
    e.bled_total := coalesce(e.bled_total, 0) + (was - e.cash);
    update public.c4tb_entries set cash = e.cash, bled_at = now(), bled_total = e.bled_total where player_id = p_player and week = p_week;
  end if;
  if c.daily_from is not null and p_day >= c.daily_from and e.day is distinct from p_day then
    update public.c4tb_entries set cash = c.start_cash, owed = 0, markers = 0, is_out = false, day = p_day, updated_at = now()
     where player_id = p_player and week = p_week returning * into e;
  end if;
  insert into public.c4tb_days (player_id, week, day, start_net, net, bled_at, played_at)
    values (p_player, p_week, p_day, e.cash - e.owed, e.cash - e.owed, now(), e.played_at)
    on conflict (player_id, day) do nothing;
  return e;
end $$;

-- PART 3
create or replace function public.c4tb_me(pid uuid, wk date, d date)
returns jsonb language plpgsql stable security definer set search_path = public as $$
declare e c4tb_entries; td c4tb_days; nm text; c c4tb_config := public.c4tb_cfg(wk); bl bigint;
begin
  if pid is null then return null; end if;
  select name into nm from c4tb_players where id = pid;
  select * into e from c4tb_entries where player_id = pid and week = wk;
  if not found then return jsonb_build_object('name', nm, 'fresh', true); end if;
  select * into td from c4tb_days where player_id = pid and day = d;
  if (c4tb_frame(d)->>'daily')::boolean and e.day is distinct from d then
    e.cash := c.start_cash; e.owed := 0; e.markers := 0; e.is_out := false;
  end if;
  bl := coalesce(e.bled_total, 0);
  if c.bleed > 0 and not e.is_out then
    bl := bl + e.cash;
    e.cash := public.c4tb_bled(e.cash, e.bled_at, now(), e.played_at, c.bleed, c.bleed_grow);
    bl := bl - e.cash;
  end if;
  return jsonb_build_object('name', nm, 'cash', e.cash, 'owed', e.owed, 'markers', e.markers,
    'out', e.is_out, 'net', e.cash - e.owed, 'bled', bl,
    'today', case when td.player_id is null then 0 else e.cash - e.owed - td.start_net end,
    'score', public.c4tb_score(pid, wk, d));
end $$;

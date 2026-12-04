-- Bleed Week (Sun 2026-12-13 to Sat 2026-12-19): $5,000, no markers, one wallet.
-- Every hour on the hour your chips bleed 1%, plus 0.1% more for each hour in a row you haven't played a hand
-- (1.1%, 1.2%, ...); playing any hand puts it back to 1%. Before you join it's a flat 1% from Sunday midnight.
alter table public.c4tb_config add column if not exists bleed numeric not null default 0;
alter table public.c4tb_config add column if not exists bleed_grow numeric not null default 0;
alter table public.c4tb_weekrules add column if not exists bleed numeric not null default 0;
alter table public.c4tb_weekrules add column if not exists bleed_grow numeric not null default 0;
alter table public.c4tb_entries add column if not exists bled_at timestamptz;
alter table public.c4tb_entries add column if not exists played_at timestamptz;
alter table public.c4tb_days add column if not exists bled_at timestamptz;
alter table public.c4tb_days add column if not exists played_at timestamptz;

insert into public.c4tb_weekrules (week, mode, start_cash, max_markers, marker_cash, marker_owed, min_bet, daily, bleed, bleed_grow)
  values ('2026-12-13', 'bleed', 5000, 0, 0, 0, 25, false, 0.01, 0.001)
  on conflict (week) do update set mode = excluded.mode, start_cash = excluded.start_cash, max_markers = excluded.max_markers,
    marker_cash = excluded.marker_cash, marker_owed = excluded.marker_owed, min_bet = excluded.min_bet, daily = excluded.daily,
    bleed = excluded.bleed, bleed_grow = excluded.bleed_grow;

create or replace function public.c4tb_cfg(p_week date)
returns public.c4tb_config language plpgsql stable security definer set search_path = public as $$
declare c c4tb_config; r c4tb_weekrules;
begin
  select * into c from c4tb_config where id = 1;
  select * into r from c4tb_weekrules where week = p_week;
  if found then
    c.start_cash := r.start_cash; c.max_markers := r.max_markers; c.marker_cash := r.marker_cash;
    c.marker_owed := r.marker_owed; c.min_bet := r.min_bet; c.bleed := r.bleed; c.bleed_grow := r.bleed_grow;
    if not r.daily then c.daily_from := null; end if;
  end if;
  return c;
end $$;
revoke all on function public.c4tb_cfg(date) from public, anon, authenticated;

-- What [amount] bleeds down to between two moments: one bite each time the clock passes an hour.
-- The bite for the hour ending at t is rate + grow x (whole hours since the last hand, before t).
create or replace function public.c4tb_bled(amount bigint, from_ts timestamptz, to_ts timestamptz, played_ts timestamptz, rate numeric, grow numeric)
returns bigint language sql immutable as $$
  select case when amount is null or amount <= 0 or rate <= 0 or from_ts is null or to_ts is null then amount else
    floor(amount * exp(coalesce((
      select sum(ln(greatest(0.000001, 1 - (rate + grow * greatest(0, (t - 1) - lp)))))
        from generate_series(fh + 1, th) t), 0)))::bigint end
  from (select floor(extract(epoch from from_ts) / 3600)::bigint fh, floor(extract(epoch from to_ts) / 3600)::bigint th,
               floor(extract(epoch from coalesce(played_ts, from_ts)) / 3600)::bigint lp) x
$$;

create or replace function public.c4tb_frame(p_today date)
returns jsonb language plpgsql stable security definer set search_path = public as $$
declare c0 public.c4tb_config; c public.c4tb_config; wk date := public.c4tb_week_of(p_today); w date;
begin
  select * into c0 from public.c4tb_config where id = 1;
  w := greatest(wk, c0.first_week);
  c := public.c4tb_cfg(w);
  return jsonb_build_object(
    'status', case when wk < c.first_week then 'upcoming' else 'live' end,
    'week', w,
    'week_no', case when wk < c.first_week then 1 else (wk - c.first_week) / 7 + 1 end,
    'day', p_today, 'day_no', extract(dow from p_today)::int + 1,
    'starts_at', (c.first_week::timestamp at time zone c.tz),
    'ends_at', ((w + 7)::timestamp at time zone c.tz),
    'day_ends_at', ((p_today + 1)::timestamp at time zone c.tz),
    'now', now(), 'start_cash', c.start_cash, 'max_markers', c.max_markers,
    'marker_cash', c.marker_cash, 'marker_owed', c.marker_owed, 'min_bet', c.min_bet,
    'bleed', c.bleed, 'bleed_grow', c.bleed_grow,
    'mode', coalesce((select r.mode from public.c4tb_weekrules r where r.week = w), ''),
    'daily', c.daily_from is not null and p_today >= c.daily_from);
end $$;

create or replace function public.c4tb_ensure(p_player uuid, p_week date, p_day date)
returns public.c4tb_entries language plpgsql security definer set search_path = public as $$
declare c public.c4tb_config; e public.c4tb_entries;
begin
  c := public.c4tb_cfg(p_week);
  -- joining a bleed week late: the $5,000 has already bled a flat 1% an hour since Sunday midnight
  insert into public.c4tb_entries (player_id, week, cash, day, bled_at, played_at)
    values (p_player, p_week,
            case when c.bleed > 0 then public.c4tb_bled(c.start_cash, (p_week::timestamp at time zone c.tz), now(), now(), c.bleed, 0) else c.start_cash end,
            p_day, now(), now())
    on conflict (player_id, week) do nothing;
  select * into e from public.c4tb_entries where player_id = p_player and week = p_week;
  if c.bleed > 0 and not e.is_out and e.bled_at is not null and date_trunc('hour', now()) > date_trunc('hour', e.bled_at) then
    e.cash := public.c4tb_bled(e.cash, e.bled_at, now(), e.played_at, c.bleed, c.bleed_grow);
    update public.c4tb_entries set cash = e.cash, bled_at = now() where player_id = p_player and week = p_week;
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

create or replace function public.c4tb_state(p_name text, p_token text)
returns jsonb language plpgsql volatile security definer set search_path = public as $$
declare pid uuid := public.c4tb_auth(p_name, p_token); d date := public.c4tb_today(); f jsonb := public.c4tb_frame(d); e public.c4tb_entries;
begin
  if pid is null then return jsonb_build_object('ok', false, 'error', 'auth'); end if;
  if f->>'status' = 'upcoming' then return f || jsonb_build_object('ok', true); end if;
  e := public.c4tb_ensure(pid, (f->>'week')::date, d);
  return f || jsonb_build_object('ok', true, 'cash', e.cash, 'owed', e.owed, 'markers', e.markers, 'out', e.is_out,
    'played_at', e.played_at);
end $$;

create or replace function public.c4tb_sync_day(p_name text, p_token text, p_week date, p_day date,
                                              p_cash bigint, p_owed bigint, p_markers int, p_out boolean)
returns jsonb language plpgsql volatile security definer set search_path = public as $$
declare
  pid uuid := public.c4tb_auth(p_name, p_token);
  d date := public.c4tb_today(); f jsonb := public.c4tb_frame(d);
  c public.c4tb_config; e public.c4tb_entries; wk date; mk int; ow bigint; cs bigint; dead boolean;
begin
  if pid is null then return jsonb_build_object('ok', false, 'error', 'auth'); end if;
  if f->>'status' = 'upcoming' then return f || jsonb_build_object('ok', false, 'error', 'upcoming'); end if;
  wk := (f->>'week')::date;
  if p_week is distinct from wk or ((f->>'daily')::boolean and p_day is distinct from d) then
    return public.c4tb_state(p_name, p_token) || jsonb_build_object('ok', false, 'error', 'rollover');
  end if;
  c := public.c4tb_cfg(wk);
  e := public.c4tb_ensure(pid, wk, d);
  if e.is_out then return public.c4tb_state(p_name, p_token) || jsonb_build_object('ok', false, 'error', 'out'); end if;
  mk := least(greatest(coalesce(p_markers, 0), e.markers), 1000);
  ow := least(greatest(coalesce(p_owed, 0), 0), c.max_markers * c.marker_owed);
  cs := greatest(coalesce(p_cash, 0), 0);
  dead := coalesce(p_out, false) or (cs < c.min_bet and ow >= c.max_markers * c.marker_owed);
  -- in a bleed week the phone has already taken this hour's bleed: the money is good as of now
  update public.c4tb_entries set cash = cs, owed = ow, markers = mk, is_out = dead, updated_at = now(),
         best_cash = greatest(coalesce(best_cash, 0), cs), bled_at = now()
   where player_id = pid and week = wk;
  update public.c4tb_days set net = cs - ow, bled_at = now() where player_id = pid and day = d;
  return f || jsonb_build_object('ok', true, 'cash', cs, 'owed', ow, 'markers', mk, 'out', dead);
end $$;
grant execute on function public.c4tb_sync_day(text, text, date, date, bigint, bigint, int, boolean) to anon, authenticated;

-- A hand was played: the bleed goes back to its base rate from the next hour.
create or replace function public.c4tb_played(p_name text, p_token text)
returns jsonb language plpgsql volatile security definer set search_path = public as $$
declare pid uuid := public.c4tb_auth(p_name, p_token); d date := public.c4tb_today(); f jsonb := public.c4tb_frame(d); wk date;
begin
  if pid is null then return jsonb_build_object('ok', false, 'error', 'auth'); end if;
  wk := (f->>'week')::date;
  update public.c4tb_entries set played_at = now() where player_id = pid and week = wk;
  update public.c4tb_days set played_at = now() where player_id = pid and day = d;
  return jsonb_build_object('ok', true);
end $$;
grant execute on function public.c4tb_played(text, text) to anon, authenticated;

create or replace function public.c4tb_me(pid uuid, wk date, d date)
returns jsonb language plpgsql stable security definer set search_path = public as $$
declare e c4tb_entries; td c4tb_days; nm text; c c4tb_config := public.c4tb_cfg(wk);
begin
  if pid is null then return null; end if;
  select name into nm from c4tb_players where id = pid;
  select * into e from c4tb_entries where player_id = pid and week = wk;
  if not found then return jsonb_build_object('name', nm, 'fresh', true); end if;
  select * into td from c4tb_days where player_id = pid and day = d;
  if (c4tb_frame(d)->>'daily')::boolean and e.day is distinct from d then
    e.cash := c.start_cash; e.owed := 0; e.markers := 0; e.is_out := false;
  end if;
  if c.bleed > 0 and not e.is_out then e.cash := public.c4tb_bled(e.cash, e.bled_at, now(), e.played_at, c.bleed, c.bleed_grow); end if;
  return jsonb_build_object('name', nm, 'cash', e.cash, 'owed', e.owed, 'markers', e.markers,
    'out', e.is_out, 'net', e.cash - e.owed,
    'today', case when td.player_id is null then 0 else e.cash - e.owed - td.start_net end,
    'score', public.c4tb_score(pid, wk, d));
end $$;

-- A week's score. Daily rules: the best 3 days' profit. Otherwise the money (less what's owed) at the
-- last midnight, and in a bleed week, bled right up to that midnight (or to now, for today).
create or replace function public.c4tb_score(pid uuid, sw date, sd date)
returns bigint language sql stable security definer set search_path = public as $$
  select case
    when cf.daily_from is not null and sw >= public.c4tb_week_of(cf.daily_from) then
      (select sum(x) from (select t.net - t.start_net x from c4tb_days t
         where t.player_id = pid and t.week = sw and t.day <= sd order by 1 desc limit 3) b)
    when cf.bleed > 0 then
      (select case when coalesce(e.is_out, false) and t.day = (select max(day) from c4tb_days z where z.player_id = pid and z.week = sw) then t.net
              else public.c4tb_bled(t.net, t.bled_at, least(now(), ((sd + 1)::timestamp at time zone cf.tz)), t.played_at, cf.bleed, cf.bleed_grow) end
         from c4tb_days t left join c4tb_entries e on e.player_id = pid and e.week = sw
        where t.player_id = pid and t.week = sw and t.day <= sd order by t.day desc limit 1)
    else (select t.net from c4tb_days t where t.player_id = pid and t.week = sw and t.day <= sd order by t.day desc limit 1)
  end from (select (public.c4tb_cfg(sw)).*) cf
$$;
revoke all on function public.c4tb_score(uuid, date, date) from public, anon, authenticated;

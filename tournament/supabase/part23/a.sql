-- Small Stack Week (Sun 2026-12-06 to Sat 2026-12-12).
-- A week can carry its own rules, which take the place of c4tb_config's for that week only:
-- one $1,000 stack for the whole week (no daily reset), one $500 marker owed back at $550,
-- $5 is the smallest bet. Every other week is untouched.
alter table public.c4tb_config add column if not exists min_bet bigint not null default 25;
alter table public.c4tb_config add column if not exists marker_cash bigint not null default 5000;

create table if not exists public.c4tb_weekrules (
  week        date primary key,      -- the Sunday the week starts
  mode        text   not null,
  start_cash  bigint not null,
  max_markers int    not null,
  marker_cash bigint not null,
  marker_owed bigint not null,
  min_bet     bigint not null,
  daily       boolean not null       -- false: one stack for the whole week
);
alter table public.c4tb_weekrules enable row level security;
revoke all on public.c4tb_weekrules from anon, authenticated;
insert into public.c4tb_weekrules (week, mode, start_cash, max_markers, marker_cash, marker_owed, min_bet, daily)
  values ('2026-12-06', 'small', 1000, 1, 500, 550, 5, false)
  on conflict (week) do update set mode = excluded.mode, start_cash = excluded.start_cash, max_markers = excluded.max_markers,
    marker_cash = excluded.marker_cash, marker_owed = excluded.marker_owed, min_bet = excluded.min_bet, daily = excluded.daily;

-- The config as it stands for one week: c4tb_config, with that week's own rules laid over it.
create or replace function public.c4tb_cfg(p_week date)
returns public.c4tb_config language plpgsql stable security definer set search_path = public as $$
declare c c4tb_config; r c4tb_weekrules;
begin
  select * into c from c4tb_config where id = 1;
  select * into r from c4tb_weekrules where week = p_week;
  if found then
    c.start_cash := r.start_cash; c.max_markers := r.max_markers; c.marker_cash := r.marker_cash;
    c.marker_owed := r.marker_owed; c.min_bet := r.min_bet;
    if not r.daily then c.daily_from := null; end if;
  end if;
  return c;
end $$;
revoke all on function public.c4tb_cfg(date) from public, anon, authenticated;

create or replace function public.c4tb_frame(p_today date)
returns jsonb language plpgsql stable security definer set search_path = public as $$
declare
  c0 public.c4tb_config; c public.c4tb_config;
  wk date := public.c4tb_week_of(p_today); w date;
begin
  select * into c0 from public.c4tb_config where id = 1;
  w := greatest(wk, c0.first_week);
  c := public.c4tb_cfg(w);
  return jsonb_build_object(
    'status',      case when wk < c.first_week then 'upcoming' else 'live' end,
    'week',        w,
    'week_no',     case when wk < c.first_week then 1 else (wk - c.first_week) / 7 + 1 end,
    'day',         p_today,
    'day_no',      extract(dow from p_today)::int + 1,
    'starts_at',   (c.first_week::timestamp at time zone c.tz),
    'ends_at',     ((w + 7)::timestamp at time zone c.tz),
    'day_ends_at', ((p_today + 1)::timestamp at time zone c.tz),
    'now',         now(),
    'start_cash',  c.start_cash,
    'max_markers', c.max_markers,
    'marker_cash', c.marker_cash,
    'marker_owed', c.marker_owed,
    'min_bet',     c.min_bet,
    'mode',        coalesce((select r.mode from public.c4tb_weekrules r where r.week = w), ''),
    'daily',       c.daily_from is not null and p_today >= c.daily_from
  );
end $$;

create or replace function public.c4tb_ensure(p_player uuid, p_week date, p_day date)
returns public.c4tb_entries language plpgsql security definer set search_path = public as $$
declare c public.c4tb_config; e public.c4tb_entries;
begin
  c := public.c4tb_cfg(p_week);
  insert into public.c4tb_entries (player_id, week, cash, day)
    values (p_player, p_week, c.start_cash, p_day)
    on conflict (player_id, week) do nothing;
  select * into e from public.c4tb_entries where player_id = p_player and week = p_week;
  -- daily rules: every new day is a fresh stack with no markers
  if c.daily_from is not null and p_day >= c.daily_from and e.day is distinct from p_day then
    update public.c4tb_entries
       set cash = c.start_cash, owed = 0, markers = 0, is_out = false, day = p_day, updated_at = now()
     where player_id = p_player and week = p_week
    returning * into e;
  end if;
  insert into public.c4tb_days (player_id, week, day, start_net, net)
    values (p_player, p_week, p_day, e.cash - e.owed, e.cash - e.owed)
    on conflict (player_id, day) do nothing;
  return e;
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
  if e.is_out then
    return public.c4tb_state(p_name, p_token) || jsonb_build_object('ok', false, 'error', 'out');
  end if;
  mk := least(greatest(coalesce(p_markers, 0), e.markers), 1000);
  ow := least(greatest(coalesce(p_owed, 0), 0), c.max_markers * c.marker_owed);
  cs := greatest(coalesce(p_cash, 0), 0);
  dead := coalesce(p_out, false) or (cs < c.min_bet and ow >= c.max_markers * c.marker_owed);
  update public.c4tb_entries
     set cash = cs, owed = ow, markers = mk, is_out = dead, updated_at = now(),
         best_cash = greatest(coalesce(best_cash, 0), cs)
   where player_id = pid and week = wk;
  update public.c4tb_days set net = cs - ow where player_id = pid and day = d;
  return f || jsonb_build_object('ok', true, 'cash', cs, 'owed', ow, 'markers', mk, 'out', dead);
end $$;
grant execute on function public.c4tb_sync_day(text, text, date, date, bigint, bigint, int, boolean) to anon, authenticated;

create or replace function public.c4tb_me(pid uuid, wk date, d date)
returns jsonb language plpgsql stable security definer set search_path = public as $$
declare e c4tb_entries; td c4tb_days; nm text;
begin
  if pid is null then return null; end if;
  select name into nm from c4tb_players where id = pid;
  select * into e from c4tb_entries where player_id = pid and week = wk;
  if not found then return jsonb_build_object('name', nm, 'fresh', true); end if;
  select * into td from c4tb_days where player_id = pid and day = d;
  -- daily rules: a wallet from an earlier day is already a fresh stack today
  if (c4tb_frame(d)->>'daily')::boolean and e.day is distinct from d then
    e.cash := (public.c4tb_cfg(wk)).start_cash; e.owed := 0; e.markers := 0; e.is_out := false;
  end if;
  return jsonb_build_object('name', nm, 'cash', e.cash, 'owed', e.owed, 'markers', e.markers,
    'out', e.is_out, 'net', e.cash - e.owed,
    'today', case when td.player_id is null then 0 else td.net - td.start_net end,
    'score', public.c4tb_score(pid, wk, d));
end $$;

-- A week's score: under daily rules the best 3 days' profit added up,
-- otherwise the money (less what's still owed) at the last midnight.
create or replace function public.c4tb_score(pid uuid, sw date, sd date)
returns bigint language sql stable security definer set search_path = public as $$
  select case
    when cf.daily_from is not null and sw >= public.c4tb_week_of(cf.daily_from) then
      (select sum(x) from (select t.net - t.start_net x from c4tb_days t
         where t.player_id = pid and t.week = sw and t.day <= sd order by 1 desc limit 3) b)
    else (select t.net from c4tb_days t where t.player_id = pid and t.week = sw and t.day <= sd order by t.day desc limit 1)
  end from (select (public.c4tb_cfg(sw)).*) cf
$$;
revoke all on function public.c4tb_score(uuid, date, date) from public, anon, authenticated;

create or replace function public.c4tb_highs(p_week date)
returns jsonb language sql stable security definer set search_path = public as $$
  select coalesce(jsonb_agg(jsonb_build_object('name', p.name,
           'best', greatest(coalesce(e.best_cash, 0), e.cash, (public.c4tb_cfg(p_week)).start_cash))
         order by greatest(coalesce(e.best_cash, 0), e.cash, (public.c4tb_cfg(p_week)).start_cash) desc, p.name), '[]')
  from c4tb_entries e join c4tb_players p on p.id = e.player_id
  where e.week = p_week and p_week < c4tb_week_of(c4tb_today())
$$;
grant execute on function public.c4tb_highs(date) to anon, authenticated;

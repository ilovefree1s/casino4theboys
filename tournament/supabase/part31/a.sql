-- Christmas Week (Sun 2026-12-20 to Sat 2026-12-26).
-- $10,000, one wallet, 3 rebuys of a fresh $10,000, most money Saturday midnight wins.
-- Every day each player gets their own tree of 25 presents: 17 money, 6 coal, 2 Grinches.
-- Money adds up; stop any time and bank it. The 3rd coal loses the day's presents.
-- A Grinch banks what you've opened, then steals 10% of your wallet, and the round's over.

-- PART 1
insert into public.c4tb_weekrules (week, mode, start_cash, max_markers, marker_cash, marker_owed, min_bet, daily, bleed, bleed_grow)
  values ('2026-12-20', 'xmas', 10000, 3, 10000, 0, 5, false, 0, 0)
  on conflict (week) do update set mode = excluded.mode, start_cash = excluded.start_cash, max_markers = excluded.max_markers,
    marker_cash = excluded.marker_cash, marker_owed = excluded.marker_owed, min_bet = excluded.min_bet, daily = excluded.daily,
    bleed = excluded.bleed, bleed_grow = excluded.bleed_grow;

create table if not exists public.c4tb_trees (
  player_id uuid   not null,
  day       date   not null,
  week      date   not null,
  layout    text   not null,                 -- 25 letters: m money, c coal, g Grinch
  amounts   int[]  not null,                 -- what each money present holds
  opened    int[]  not null default '{}',
  coal      int    not null default 0,
  pending   bigint not null default 0,       -- opened today, not banked yet
  result    text   not null default 'open',  -- open | banked | coaled | grinched
  banked    bigint not null default 0,
  stolen    bigint not null default 0,
  primary key (player_id, day)
);
alter table public.c4tb_trees enable row level security;
revoke all on public.c4tb_trees from anon, authenticated;

-- PART 2
-- Today's tree as the player may see it: what's been opened, and everything once the round's over.
create or replace function public.c4tb_tree_view(t public.c4tb_trees, cash bigint, delta bigint)
returns jsonb language sql stable as $$
  select jsonb_build_object('ok', true, 'day', t.day, 'coal', t.coal, 'pending', t.pending, 'result', t.result,
    'banked', t.banked, 'stolen', t.stolen, 'cash', cash, 'delta', delta,
    'cells', (select jsonb_agg(case when t.result <> 'open' or i = any(t.opened)
                 then jsonb_build_object('i', i, 'k', substr(t.layout, i + 1, 1), 'a', t.amounts[i + 1], 'o', i = any(t.opened))
                 else jsonb_build_object('i', i) end order by i)
                from generate_series(0, 24) i))
$$;

-- One call does it all: p_act 'look' (deals today's tree if need be), 'open' (with p_idx) or 'bank'.
create or replace function public.c4tb_tree(p_name text, p_token text, p_act text, p_idx int)
returns jsonb language plpgsql volatile security definer set search_path = public as $$
declare
  pid uuid := public.c4tb_auth(p_name, p_token);
  d date := public.c4tb_today(); f jsonb := public.c4tb_frame(d); wk date; e public.c4tb_entries; t public.c4tb_trees;
  lay text; amts int[]; k text; delta bigint := 0; pool int[] := array[250,250,250,500,500,500,500,750,750,1000,1000,1000,1500,1500,2000,2500];
begin
  if pid is null then return jsonb_build_object('ok', false, 'error', 'auth'); end if;
  wk := (f->>'week')::date;
  if f->>'status' <> 'live' or not exists (select 1 from c4tb_weekrules where week = wk and mode = 'xmas') then
    return jsonb_build_object('ok', false, 'error', 'not_xmas');
  end if;
  e := public.c4tb_ensure(pid, wk, d);
  if e.is_out then return jsonb_build_object('ok', false, 'error', 'out'); end if;
  select * into t from c4tb_trees where player_id = pid and day = d for update;
  if not found then
    select string_agg(x, '' order by random()) into lay
      from (select 'm' x from generate_series(1, 17) union all select 'c' from generate_series(1, 6) union all select 'g' from generate_series(1, 2)) s;
    select array_agg(pool[1 + floor(random() * array_length(pool, 1))::int]) into amts from generate_series(1, 25);
    insert into c4tb_trees (player_id, day, week, layout, amounts) values (pid, d, wk, lay, amts) returning * into t;
  end if;
  if p_act = 'open' and t.result = 'open' and p_idx between 0 and 24 and not (p_idx = any(t.opened)) then
    k := substr(t.layout, p_idx + 1, 1);
    t.opened := t.opened || p_idx;
    if k = 'm' then t.pending := t.pending + t.amounts[p_idx + 1];
    elsif k = 'c' then
      t.coal := t.coal + 1;
      if t.coal >= 3 then t.result := 'coaled'; t.pending := 0; end if;
    else
      -- the Grinch: what's opened is banked, then he takes 10% of the wallet
      t.banked := t.pending; t.pending := 0;
      t.stolen := floor((e.cash + t.banked) * 0.10);
      delta := t.banked - t.stolen; t.result := 'grinched';
    end if;
  elsif p_act = 'bank' and t.result = 'open' and t.pending > 0 then
    t.banked := t.pending; delta := t.pending; t.pending := 0; t.result := 'banked';
  end if;
  update c4tb_trees set opened = t.opened, coal = t.coal, pending = t.pending, result = t.result, banked = t.banked, stolen = t.stolen
   where player_id = pid and day = d;
  if delta <> 0 then
    update c4tb_entries set cash = greatest(cash + delta, 0), best_cash = greatest(coalesce(best_cash, 0), cash + delta), updated_at = now()
     where player_id = pid and week = wk returning * into e;
    update c4tb_days set net = e.cash - e.owed where player_id = pid and day = d;
  end if;
  return public.c4tb_tree_view(t, e.cash, delta);
end $$;
grant execute on function public.c4tb_tree(text, text, text, int) to anon, authenticated;
revoke all on function public.c4tb_tree_view(public.c4tb_trees, bigint, bigint) from public, anon, authenticated;

-- PART 3
-- Everyone's tree today, for the board.
create or replace function public.c4tb_tree_board(p_day date)
returns jsonb language sql stable security definer set search_path = public as $$
  select coalesce(jsonb_agg(jsonb_build_object('name', p.name, 'result', t.result, 'banked', t.banked, 'stolen', t.stolen,
           'pending', t.pending, 'coal', t.coal, 'opened', coalesce(array_length(t.opened, 1), 0))
           order by (t.banked - t.stolen) desc, p.name), '[]'::jsonb)
    from c4tb_trees t join c4tb_players p on p.id = t.player_id where t.day = p_day
$$;
grant execute on function public.c4tb_tree_board(date) to anon, authenticated;

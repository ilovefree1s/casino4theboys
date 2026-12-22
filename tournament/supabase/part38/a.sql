-- Christmas Week: from Wednesday 23 December each tree has 1 Grinch instead of 2 (the spare present holds money).
create or replace function public.c4tb_tree(p_name text, p_token text, p_act text, p_idx int)
returns jsonb language plpgsql volatile security definer set search_path = public as $$
declare
  pid uuid := public.c4tb_auth(p_name, p_token);
  d date := public.c4tb_today(); f jsonb := public.c4tb_frame(d); wk date; e public.c4tb_entries; t public.c4tb_trees;
  lay text; amts int[]; ng int := case when public.c4tb_today() > date '2026-12-22' then 1 else 2 end; k text; delta bigint := 0; pool int[] := array[250,250,250,500,500,500,500,750,750,1000,1000,1000,1500,1500,2000,2500];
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
      from (select 'm' x from generate_series(1, 19 - ng) union all select 'c' from generate_series(1, 6) union all select 'g' from generate_series(1, ng)) s;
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
      -- the Grinch: today's opened presents are gone, and he takes 10% of the wallet
      t.stolen := floor(e.cash * 0.10);
      delta := -t.stolen; t.result := 'grinched';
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

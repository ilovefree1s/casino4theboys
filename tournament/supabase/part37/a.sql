-- part37: Gen Pop markers are unlimited, one at a time: pay the last one back and you can take another.
-- PART 1: no cap on how many this week
update public.c4tb_weekrules set max_markers = 1000 where week = '2026-12-13';
select week, mode, start_cash, max_markers, marker_cash, marker_owed from public.c4tb_weekrules where week = '2026-12-13';

-- PART 2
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
  -- out: broke with every marker or rebuy used (never in Christmas Week, where the tree is the way back)
  -- Gen Pop: markers as long as the last one's paid back, so broke while still owing one is out
  dead := coalesce(p_out, false) or (case when exists (select 1 from public.c4tb_weekrules r where r.week = wk and r.mode = 'small')
                                          then cs < c.min_bet and ow > 0
                                          else cs < c.min_bet and mk >= c.max_markers and ow >= c.max_markers * c.marker_owed
                                               and not exists (select 1 from public.c4tb_weekrules r where r.week = wk and r.mode = 'xmas') end);
  -- in a bleed week the phone has already taken this hour's bleed: the money is good as of now
  update public.c4tb_entries set cash = cs, owed = ow, markers = mk, is_out = dead, updated_at = now(),
         best_cash = greatest(coalesce(best_cash, 0), cs), bled_at = now()
   where player_id = pid and week = wk;
  update public.c4tb_days set net = cs - ow, bled_at = now() where player_id = pid and day = d;
  return f || jsonb_build_object('ok', true, 'cash', cs, 'owed', ow, 'markers', mk, 'out', dead);
end $$;

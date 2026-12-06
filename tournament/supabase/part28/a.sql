-- Bleed Week: the TODAY tab. Everyone's money right now (with the bleed up to this hour) and what they've bled out.
create or replace function public.c4tb_bleed_board(p_week date)
returns jsonb language plpgsql stable security definer set search_path = public as $$
declare c public.c4tb_config := public.c4tb_cfg(p_week);
begin
  return coalesce((
    select jsonb_agg(jsonb_build_object('name', name, 'cash', cash, 'bled', bled, 'out', is_out) order by cash desc, name)
      from (
        select p.name, e.is_out,
               case when c.bleed > 0 and not e.is_out then public.c4tb_bled(e.cash, e.bled_at, now(), e.played_at, c.bleed, c.bleed_grow) else e.cash end as cash,
               coalesce(e.bled_total, 0) + (e.cash - case when c.bleed > 0 and not e.is_out then public.c4tb_bled(e.cash, e.bled_at, now(), e.played_at, c.bleed, c.bleed_grow) else e.cash end) as bled
          from public.c4tb_entries e join public.c4tb_players p on p.id = e.player_id
         where e.week = p_week
      ) x), '[]'::jsonb);
end $$;
grant execute on function public.c4tb_bleed_board(date) to anon, authenticated;

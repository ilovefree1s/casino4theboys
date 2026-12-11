-- part35: Bleed Week's TODAY tab shows each player's + or - for today (the week tab has the totals).
-- Same reading as your own TODAY: money now (bled to now) less what's owed, less what you started today with.
create or replace function public.c4tb_bleed_board(p_week date)
returns jsonb language plpgsql stable security definer set search_path = public as $$
declare c public.c4tb_config := public.c4tb_cfg(p_week); d date := public.c4tb_today();
begin
  return coalesce((
    select jsonb_agg(jsonb_build_object('name', name, 'cash', cash, 'bled', bled, 'out', is_out,
                                        'today', today, 'played', played) order by cash desc, name)
      from (
        select p.name, e.is_out, x.cash,
               coalesce(e.bled_total, 0) + (e.cash - x.cash) as bled,
               case when td.player_id is null then 0 else x.cash - coalesce(e.owed, 0) - td.start_net end as today,
               td.player_id is not null as played
          from public.c4tb_entries e
          join public.c4tb_players p on p.id = e.player_id
          cross join lateral (select case when c.bleed > 0 and not e.is_out
                                          then public.c4tb_bled(e.cash, e.bled_at, now(), e.played_at, c.bleed, c.bleed_grow)
                                          else e.cash end as cash) x
          left join public.c4tb_days td on td.player_id = e.player_id and td.day = d
         where e.week = p_week
      ) y), '[]'::jsonb);
end $$;
grant execute on function public.c4tb_bleed_board(date) to anon, authenticated;

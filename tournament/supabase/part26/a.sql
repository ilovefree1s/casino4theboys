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

create or replace function public.c4tb_ensure(p_player uuid, p_week date, p_day date)
returns public.c4tb_entries language plpgsql security definer set search_path = public as $$
declare c public.c4tb_config; e public.c4tb_entries;
begin
  c := public.c4tb_cfg(p_week);
  -- a bleed week: your bleed starts the first time you log in, or 24 hours after the start, whichever comes first;
  -- joining after those 24 hours, the $5,000 has bled a flat 1% an hour since then
  insert into public.c4tb_entries (player_id, week, cash, day, bled_at, played_at)
    values (p_player, p_week,
            case when c.bleed > 0 then public.c4tb_bled(c.start_cash, (p_week::timestamp at time zone c.tz) + interval '24 hours', now(), now(), c.bleed, 0) else c.start_cash end,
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

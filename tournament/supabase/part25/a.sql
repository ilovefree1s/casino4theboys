-- Swap: Bleed Week moves to Dec 6-12, Gen Pop Week to Dec 13-19.
delete from public.c4tb_weekrules where week in ('2026-12-06', '2026-12-13');
insert into public.c4tb_weekrules (week, mode, start_cash, max_markers, marker_cash, marker_owed, min_bet, daily, bleed, bleed_grow) values
  ('2026-12-06', 'bleed', 5000, 0, 0, 0, 25, false, 0.01, 0.001),
  ('2026-12-13', 'small', 1000, 1, 500, 550, 5, false, 0, 0);
select week, mode, start_cash, bleed from public.c4tb_weekrules order by week;

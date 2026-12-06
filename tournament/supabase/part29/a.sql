-- Bleed Week starts at $10,000 instead of $5,000; everyone already in gets the extra $5,000 (out players come back in).
update public.c4tb_weekrules set start_cash = 10000 where week = '2026-12-06';
update public.c4tb_entries set cash = cash + 5000, is_out = false, updated_at = now() where week = '2026-12-06';
update public.c4tb_days set start_net = start_net + 5000, net = net + 5000 where week = '2026-12-06';
select p.name, e.cash, e.is_out from public.c4tb_entries e join public.c4tb_players p on p.id = e.player_id where e.week = '2026-12-06' order by e.cash desc;

-- VS MODE (part 2 of 3): staying seen, and inviting.
-- Every few seconds: I'm here (and where). Back: who else is, invites waiting for me, and my room.
create or replace function public.c4tb_vs_ping(p_name text, p_token text, p_at text)
returns jsonb language plpgsql volatile security definer set search_path = public as $$
declare me uuid := public.c4tb_auth(p_name, p_token); r public.c4tb_vs_rooms;
begin
  if me is null then return jsonb_build_object('ok', false, 'error', 'auth'); end if;
  insert into c4tb_vs_seen (player_id, seen_at, at) values (me, now(), left(coalesce(p_at, ''), 40))
    on conflict (player_id) do update set seen_at = now(), at = excluded.at;
  -- an invite nobody answered in two minutes goes away
  update c4tb_vs_rooms set status = 'closed', updated_at = now() where status = 'invited' and created_at < now() - interval '2 minutes';
  select * into r from c4tb_vs_rooms where (host_id = me or guest_id = me) and status <> 'closed' order by updated_at desc limit 1;
  return jsonb_build_object('ok', true, 'now', now(),
    'online', coalesce((select jsonb_agg(jsonb_build_object('name', p.name, 'at', s.at) order by p.name)
        from c4tb_vs_seen s join c4tb_players p on p.id = s.player_id
       where s.player_id <> me and s.seen_at > now() - interval '45 seconds'), '[]'::jsonb),
    'invites', coalesce((select jsonb_agg(public.c4tb_vs_view(x, me) order by x.created_at desc)
        from c4tb_vs_rooms x where x.guest_id = me and x.status = 'invited'), '[]'::jsonb),
    'mine', case when r.id is null then null else public.c4tb_vs_view(r, me) end);
end $$;
grant execute on function public.c4tb_vs_ping(text, text, text) to anon, authenticated;

-- Invite someone to sit with me (p_game: the table, or '' for the lobby; p_money: 'real' or 'free').
create or replace function public.c4tb_vs_invite(p_name text, p_token text, p_to text, p_game text, p_money text)
returns jsonb language plpgsql volatile security definer set search_path = public as $$
declare me uuid := public.c4tb_auth(p_name, p_token); them uuid; r public.c4tb_vs_rooms;
begin
  if me is null then return jsonb_build_object('ok', false, 'error', 'auth'); end if;
  select id into them from c4tb_players where lower(name) = lower(btrim(p_to));
  if them is null or them = me then return jsonb_build_object('ok', false, 'error', 'who'); end if;
  update c4tb_vs_rooms set status = 'closed', updated_at = now() where (host_id = me or guest_id = me) and status <> 'closed';
  insert into c4tb_vs_rooms (host_id, guest_id, game, money)
    values (me, them, left(coalesce(p_game, ''), 40), case when p_money = 'free' then 'free' else 'real' end) returning * into r;
  return jsonb_build_object('ok', true) || public.c4tb_vs_view(r, me);
end $$;
grant execute on function public.c4tb_vs_invite(text, text, text, text, text) to anon, authenticated;

-- Yes or no to an invite.
create or replace function public.c4tb_vs_answer(p_name text, p_token text, p_room uuid, p_yes boolean)
returns jsonb language plpgsql volatile security definer set search_path = public as $$
declare me uuid := public.c4tb_auth(p_name, p_token); r public.c4tb_vs_rooms;
begin
  if me is null then return jsonb_build_object('ok', false, 'error', 'auth'); end if;
  select * into r from c4tb_vs_rooms where id = p_room and guest_id = me and status = 'invited' for update;
  if not found then return jsonb_build_object('ok', false, 'error', 'gone'); end if;
  if p_yes then
    update c4tb_vs_rooms set status = 'closed', updated_at = now() where (host_id = me or guest_id = me) and status <> 'closed' and id <> r.id;
  end if;
  update c4tb_vs_rooms set status = case when p_yes then 'open' else 'closed' end, updated_at = now() where id = r.id returning * into r;
  return jsonb_build_object('ok', true) || public.c4tb_vs_view(r, me);
end $$;
grant execute on function public.c4tb_vs_answer(text, text, uuid, boolean) to anon, authenticated;

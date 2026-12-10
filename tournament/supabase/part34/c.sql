-- VS MODE (part 3 of 3): the room's messages back and forth, and getting up.
-- Something for the other seat (a bet, a deal, a hand). A 'game' message moves the room to that table.
create or replace function public.c4tb_vs_send(p_name text, p_token text, p_room uuid, p_body jsonb)
returns jsonb language plpgsql volatile security definer set search_path = public as $$
declare me uuid := public.c4tb_auth(p_name, p_token); r public.c4tb_vs_rooms; nid bigint;
begin
  if me is null then return jsonb_build_object('ok', false, 'error', 'auth'); end if;
  select * into r from c4tb_vs_rooms where id = p_room and (host_id = me or guest_id = me);
  if not found or r.status = 'closed' then return jsonb_build_object('ok', false, 'error', 'closed'); end if;
  if octet_length(p_body::text) > 8000 then return jsonb_build_object('ok', false, 'error', 'big'); end if;
  insert into c4tb_vs_msgs (room_id, from_id, body) values (r.id, me, p_body) returning id into nid;
  update c4tb_vs_rooms set updated_at = now(),
         game = case when p_body->>'t' = 'game' then left(coalesce(p_body->>'game', ''), 40) else game end
   where id = r.id;
  -- now and then, sweep out messages nobody needs any more
  if nid % 200 = 0 then delete from c4tb_vs_msgs where at < now() - interval '6 hours'; end if;
  return jsonb_build_object('ok', true, 'id', nid);
end $$;
grant execute on function public.c4tb_vs_send(text, text, uuid, jsonb) to anon, authenticated;

-- What the other seat sent after p_after, and how the room stands.
create or replace function public.c4tb_vs_poll(p_name text, p_token text, p_room uuid, p_after bigint)
returns jsonb language plpgsql volatile security definer set search_path = public as $$
declare me uuid := public.c4tb_auth(p_name, p_token); r public.c4tb_vs_rooms;
begin
  if me is null then return jsonb_build_object('ok', false, 'error', 'auth'); end if;
  select * into r from c4tb_vs_rooms where id = p_room and (host_id = me or guest_id = me);
  if not found then return jsonb_build_object('ok', false, 'error', 'gone'); end if;
  update c4tb_vs_seen set seen_at = now() where player_id = me;
  return jsonb_build_object('ok', true) || public.c4tb_vs_view(r, me) || jsonb_build_object(
    'msgs', coalesce((select jsonb_agg(jsonb_build_object('id', m.id, 'b', m.body) order by m.id)
                        from c4tb_vs_msgs m where m.room_id = r.id and m.from_id <> me and m.id > coalesce(p_after, 0)), '[]'::jsonb),
    'last', coalesce((select max(id) from c4tb_vs_msgs where room_id = r.id), 0));
end $$;
grant execute on function public.c4tb_vs_poll(text, text, uuid, bigint) to anon, authenticated;

-- Get up from the table (either seat): the room closes for both.
create or replace function public.c4tb_vs_leave(p_name text, p_token text, p_room uuid)
returns jsonb language plpgsql volatile security definer set search_path = public as $$
declare me uuid := public.c4tb_auth(p_name, p_token);
begin
  if me is null then return jsonb_build_object('ok', false, 'error', 'auth'); end if;
  update c4tb_vs_rooms set status = 'closed', updated_at = now() where id = p_room and (host_id = me or guest_id = me);
  return jsonb_build_object('ok', true);
end $$;
grant execute on function public.c4tb_vs_leave(text, text, uuid) to anon, authenticated;

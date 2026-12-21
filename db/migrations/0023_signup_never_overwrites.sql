-- 0023 (2026-12-19): a sign-up never changes an address that is already on the list.
--
-- Until now a second sign-up with the same address overwrote that row's choices (the weekly summary, the consent
-- wording and time) and put an unsubscribed address back to 'pending'. Anyone who knew someone's address could do
-- that: switch off a confirmed reader's weekly summary, replace the consent record the PDPA relies on, or put an
-- unsubscribed person back in the queue for a confirmation e-mail. Nobody can prove they own an address through this
-- form, so it now only ever adds new addresses. Changing an existing address's choices waits for the confirmation
-- link that the account system will send (decision 0016).
--
-- The answer is still 'ok' either way, so it never tells anyone whether an address has signed up.
create or replace function community.submit_signup(p_email text, p_type text, p_answer text, p_weekly boolean,
                                        p_consent_version text, p_client_key text)
returns text
language plpgsql
security definer
set search_path = pg_catalog, community
as $$
declare
  v_email text := lower(regexp_replace(coalesce(p_email, ''), '^\s+|\s+$', '', 'g'));
  v_sender int;
  v_everyone int;
begin
  if char_length(v_email) > 254
     or v_email !~ '^[^[:space:]@<>"'',;:\\]+@[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$'
     or (p_type is null) <> (p_answer is null)
     or (p_type is not null and (p_type !~ '^[a-z]{1,20}$' or p_answer !~ '^[a-z]{1,20}$'))
     or p_weekly is null
     or p_consent_version is null or p_consent_version !~ '^\d{4}-\d{2}-\d{2}$'
     or p_client_key is null or p_client_key !~ '^[0-9a-f]{32}$' then
    return 'invalid';
  end if;

  select count(*) into v_sender from community.signups
   where client_key = p_client_key and consented_at > now() - interval '1 hour';
  select count(*) into v_everyone from community.signups where consented_at > now() - interval '1 hour';
  if v_sender >= 5 or v_everyone >= 500 then
    return 'limited';
  end if;

  insert into community.signups (email, starting_type, starting_answer, wants_weekly, consent_version, client_key)
  values (v_email, p_type, p_answer, p_weekly, p_consent_version, p_client_key)
  on conflict (email) do nothing;

  -- the sender's key is needed only for the hourly limit; forget it after seven days
  update community.signups set client_key = null
   where client_key is not null and consented_at < now() - interval '7 days';
  return 'ok';
end $$;

revoke all on function community.submit_signup(text, text, text, boolean, text, text) from public;
grant execute on function community.submit_signup(text, text, text, boolean, text, text) to web_reader;

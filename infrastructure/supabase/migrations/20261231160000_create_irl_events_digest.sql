-- Where scheduled runs of irl-events-digest save their tables: a private schema, not public, which
-- Supabase's API exposes. The workflow creates the tables itself, so none are defined here.

create schema irl_events_digest;

-- The login has no password here, so it can't sign in until one is set by hand.
-- Never put a password in a migration: this repo is public.

-- For the workflow: can create tables in this schema, and owns the ones it creates. It is granted
-- nothing in any other schema.
create role irl_events_digest_writer with login;
grant usage, create on schema irl_events_digest to irl_events_digest_writer;
alter role irl_events_digest_writer set search_path = irl_events_digest;

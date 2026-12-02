-- =====================================================================
-- 2026-12-02_site_settings.sql
--
-- Adds a small key/value table for one-off site settings that aren't part
-- of any list. First use: the round profile photo in the hero
-- (key = 'profile_photo', value = a "data:image/...;base64,..." URL),
-- which the editor can add, replace or remove from the site.
--
-- Only the backend reads and writes this table, with the service key
-- (which bypasses Row Level Security). RLS is switched on with no policies,
-- so the public anon key cannot read or change it directly.
--
-- HOW TO RUN: once, in Supabase -> SQL Editor (paste everything, click Run).
-- It is idempotent: the table uses IF NOT EXISTS and enabling RLS again is
-- harmless, so running it twice does nothing.
--
-- Until this runs, the site still loads (no table = no photo, so the "JL"
-- circle shows), but saving a photo in the editor returns 409 with a
-- "run the migration" message.
-- =====================================================================

CREATE TABLE IF NOT EXISTS public.site_settings (
  key        text PRIMARY KEY,
  value      text,
  updated_at timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE public.site_settings ENABLE ROW LEVEL SECURITY;

-- Make PostgREST (the Supabase API) see the new table immediately
NOTIFY pgrst, 'reload schema';

-- =====================================================================
-- 2026-12-02_archive.sql
--
-- Adds an "archived" flag to every list the editor manages. Archived rows
-- stay in the database and are still shown to the signed-in editor (marked
-- "Archived"), but the API never returns them to the public site.
--
-- HOW TO RUN: once, in Supabase -> SQL Editor (paste everything, click Run).
-- It is idempotent: every column uses IF NOT EXISTS, so running it again
-- does nothing. Existing rows start as not archived (false).
--
-- Until this runs, the site still loads (no column = nothing archived), but
-- pressing Archive in the editor returns 409 with a "run the migration" message.
-- =====================================================================

ALTER TABLE public.work_experience   ADD COLUMN IF NOT EXISTS archived boolean NOT NULL DEFAULT false;
ALTER TABLE public.community_service ADD COLUMN IF NOT EXISTS archived boolean NOT NULL DEFAULT false;
ALTER TABLE public.other_information ADD COLUMN IF NOT EXISTS archived boolean NOT NULL DEFAULT false;
ALTER TABLE public.e_portfolio       ADD COLUMN IF NOT EXISTS archived boolean NOT NULL DEFAULT false;
ALTER TABLE public.education         ADD COLUMN IF NOT EXISTS archived boolean NOT NULL DEFAULT false;
ALTER TABLE public.skills            ADD COLUMN IF NOT EXISTS archived boolean NOT NULL DEFAULT false;

-- Make PostgREST (the Supabase API) see the new columns immediately
NOTIFY pgrst, 'reload schema';

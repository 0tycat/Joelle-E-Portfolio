-- =====================================================================
-- 2026-12-01_ordering.sql
--
-- Adds editor-controlled ordering (drag and drop) plus a few columns the
-- app already sends.
--
-- HOW TO RUN: run once in Supabase -> SQL Editor (paste and click Run).
-- It is idempotent: every statement uses IF NOT EXISTS, so running it a
-- second time does nothing. Nothing is dropped or overwritten.
--
-- Until this runs, the site still loads (rows are sorted in the backend
-- and a missing sort_order just means "no custom order"), but saving a new
-- order returns 409 from PUT /api/order/<collection>.
-- =====================================================================

-- Display order for each list (NULL = no custom order yet; shown last)
ALTER TABLE public.work_experience   ADD COLUMN IF NOT EXISTS sort_order integer;
ALTER TABLE public.community_service ADD COLUMN IF NOT EXISTS sort_order integer;
ALTER TABLE public.other_information ADD COLUMN IF NOT EXISTS sort_order integer;
ALTER TABLE public.e_portfolio       ADD COLUMN IF NOT EXISTS sort_order integer;
ALTER TABLE public.education         ADD COLUMN IF NOT EXISTS sort_order integer;
ALTER TABLE public.skills            ADD COLUMN IF NOT EXISTS sort_order integer;

-- Skill grouping (e.g. "Languages", "Tools")
ALTER TABLE public.skills ADD COLUMN IF NOT EXISTS category text;

-- Project details used by the project editor
ALTER TABLE public.other_information ADD COLUMN IF NOT EXISTS technologies text;
ALTER TABLE public.other_information ADD COLUMN IF NOT EXISTS url text;

-- Optional indexes (cheap; tables are small)
CREATE INDEX IF NOT EXISTS work_experience_sort_order_idx   ON public.work_experience   (sort_order);
CREATE INDEX IF NOT EXISTS community_service_sort_order_idx ON public.community_service (sort_order);
CREATE INDEX IF NOT EXISTS other_information_sort_order_idx ON public.other_information (sort_order);
CREATE INDEX IF NOT EXISTS e_portfolio_sort_order_idx       ON public.e_portfolio       (sort_order);
CREATE INDEX IF NOT EXISTS education_sort_order_idx         ON public.education         (sort_order);
CREATE INDEX IF NOT EXISTS skills_sort_order_idx            ON public.skills            (sort_order);

-- Make PostgREST (the Supabase API) see the new columns immediately
NOTIFY pgrst, 'reload schema';

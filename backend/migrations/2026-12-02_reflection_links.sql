-- =====================================================================
-- 2026-12-02_reflection_links.sql
--
-- Lets each E-Portfolio reflection (e_portfolio row) belong to one project
-- or experience entry, so the site shows it as "Read my reflection" on
-- that card instead of in a separate section.
--
-- linked_entry = '<collection>:<id>', where collection is
--   work      -> work_experience.id
--   community -> community_service.id
--   projects  -> other_information.id
-- NULL = not linked yet (only the editor sees these, under "Unlinked reflections").
--
-- HOW TO RUN: once, in Supabase -> SQL Editor (paste everything, click Run).
-- Safe to run again: the column uses IF NOT EXISTS and the starting links
-- below only fill rows that are still unlinked.
-- =====================================================================

ALTER TABLE public.e_portfolio ADD COLUMN IF NOT EXISTS linked_entry text;

-- Starting links for the five existing reflections (matched on 2026-12-02).
-- Each only applies if both rows still exist and the reflection is unlinked.
-- Change any of them later from the site's editor.
UPDATE public.e_portfolio e SET linked_entry = 'community:3'   -- Hon. General Secretary, SMU Kendo Club
  WHERE e.id = 1 AND e.linked_entry IS NULL
    AND EXISTS (SELECT 1 FROM public.community_service c WHERE c.id = 3);
UPDATE public.e_portfolio e SET linked_entry = 'community:1'   -- Uni-Y Craft It (Run 1)
  WHERE e.id = 2 AND e.linked_entry IS NULL
    AND EXISTS (SELECT 1 FROM public.community_service c WHERE c.id = 1);
UPDATE public.e_portfolio e SET linked_entry = 'projects:1'    -- Modelling and Data Analytics module project
  WHERE e.id = 3 AND e.linked_entry IS NULL
    AND EXISTS (SELECT 1 FROM public.other_information p WHERE p.id = 1);
UPDATE public.e_portfolio e SET linked_entry = 'projects:2'    -- Software Project Management module project
  WHERE e.id = 4 AND e.linked_entry IS NULL
    AND EXISTS (SELECT 1 FROM public.other_information p WHERE p.id = 2);
UPDATE public.e_portfolio e SET linked_entry = 'work:1'        -- UNIQLO JEM, Associate Part Time Retailer
  WHERE e.id = 5 AND e.linked_entry IS NULL
    AND EXISTS (SELECT 1 FROM public.work_experience w WHERE w.id = 1);

CREATE INDEX IF NOT EXISTS e_portfolio_linked_entry_idx ON public.e_portfolio (linked_entry);

-- Make PostgREST (the Supabase API) see the new column immediately
NOTIFY pgrst, 'reload schema';

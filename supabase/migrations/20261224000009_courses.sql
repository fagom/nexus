-- What a course page says beyond the syllabus (tagline, audience, outcomes). Null for tracks that
-- still use the older step-through lessons.
alter table public.tracks add column course jsonb;

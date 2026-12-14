-- Open-ended plans: no template and no end date. The learner studies at a weekly pace until
-- everything they chose has been covered.
alter table public.study_plans alter column template_id drop not null;
alter table public.study_plans alter column end_date drop not null;

-- Onboarding answers, one row per learner.
create table public.user_profile (
  user_id      uuid primary key references public.app_users(id) on delete cascade,
  level        text not null default 'L6',
  target_date  date,
  days         text[] not null default '{}',          -- 'mon' … 'sun'
  minutes      integer not null default 90,           -- per study day
  tracks       text[] not null default '{}',
  strong       text[] not null default '{}',          -- module ids to skim
  onboarded_at timestamptz not null default now()
);
alter table public.user_profile enable row level security;

-- Study planner: templates (seeded), the learner's plans and the dated items on their calendar.

create table public.plan_templates (
  id        text primary key,               -- 'senior-staff-26w'
  title     text not null,
  weeks     integer not null,
  level     text not null,
  summary   text not null default '',
  body      jsonb not null,                 -- phases: weeks, focus, modules, problem topics, mocks
  sort      integer not null default 0
);

create table public.study_plans (
  id           uuid primary key default gen_random_uuid(),
  user_id      uuid not null references public.app_users(id) on delete cascade,
  template_id  text not null references public.plan_templates(id),
  title        text not null,
  start_date   date not null,
  end_date     date not null,
  settings     jsonb not null,              -- availability minutes per weekday, tracks, mix, skipped modules
  active       boolean not null default true,
  created_at   timestamptz not null default now(),
  updated_at   timestamptz not null default now(),
  constraint study_plans_dates_chk check (end_date > start_date)
);
create unique index study_plans_one_active on public.study_plans (user_id) where active;

create table public.plan_items (
  id          uuid primary key default gen_random_uuid(),
  plan_id     uuid not null references public.study_plans(id) on delete cascade,
  day         date not null,
  position    integer not null default 0,
  kind        text not null check (kind in ('lesson','problem','review','mock','milestone')),
  ref_id      text not null,
  title       text not null,
  minutes     integer not null,
  phase       integer not null default 1,
  status      text not null default 'todo' check (status in ('todo','done','skipped')),
  done_at     timestamptz,
  meta        jsonb not null default '{}'
);
create index plan_items_plan_day_idx on public.plan_items (plan_id, day, position);
create index plan_items_ref_idx on public.plan_items (plan_id, kind, ref_id);

-- A secret token for the subscribable calendar feed (/api/plan.ics?token=…).
alter table public.app_users add column ics_token text not null default encode(gen_random_bytes(18), 'hex');

alter table public.plan_templates enable row level security;
alter table public.study_plans enable row level security;
alter table public.plan_items enable row level security;

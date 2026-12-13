-- Hands-on labs (seeded from content/*.lab.py) and what the learner has done in them.
create table public.labs (
  id         text primary key,                 -- lesson id, or '<module id>/_project'
  module_id  text not null references public.modules(id) on delete cascade,
  lesson_id  text references public.lessons(id) on delete cascade,
  title      text not null,
  minutes    integer not null default 20,
  sort       integer not null default 0,
  body       jsonb not null                    -- items; solutions and checks are never sent as is
);
alter table public.labs enable row level security;

create table public.lab_progress (
  user_id    uuid not null references public.app_users(id) on delete cascade,
  lab_id     text not null references public.labs(id) on delete cascade,
  item       integer not null,                 -- index of the task inside the lab
  passed     boolean not null default false,
  code       text not null default '',
  updated_at timestamptz not null default now(),
  primary key (user_id, lab_id, item)
);
alter table public.lab_progress enable row level security;

-- Plans can schedule labs after their lessons.
alter table public.plan_items drop constraint plan_items_kind_check;
alter table public.plan_items add constraint plan_items_kind_check
  check (kind in ('lesson','lab','problem','review','mock','milestone'));

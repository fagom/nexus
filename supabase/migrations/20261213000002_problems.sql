-- Coding problems (LeetCode-style), curated lists, and the learner's submissions.
-- Hidden tests live in problems.hidden_tests; the API never returns that column.

create table public.problems (
  slug         text primary key,
  title        text not null,
  difficulty   text not null check (difficulty in ('easy','medium','hard')),
  topics       text[] not null default '{}',
  statement    text not null,
  body         jsonb not null,           -- examples, constraints, hints, editorial, starters, signature
  tests        jsonb not null,           -- visible tests
  hidden_tests jsonb not null default '[]',
  sort         integer not null default 0,
  updated_at   timestamptz not null default now()
);
create index problems_difficulty_idx on public.problems (difficulty, sort);

create table public.problem_lists (
  id       text primary key,
  title    text not null,
  summary  text not null default '',
  slugs    text[] not null,
  sort     integer not null default 0
);

create table public.submissions (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid not null references public.app_users(id) on delete cascade,
  problem     text not null references public.problems(slug) on delete cascade,
  language    text not null,
  code        text not null,
  verdict     text not null check (verdict in ('accepted','wrong_answer','runtime_error','time_limit','compile_error','internal_error')),
  passed      integer not null default 0,
  total       integer not null default 0,
  ms          integer,
  detail      jsonb not null default '{}',   -- first failure (visible tests only), stderr excerpt
  review      jsonb,                         -- AI code review, when requested
  created_at  timestamptz not null default now()
);
create index submissions_user_idx on public.submissions (user_id, created_at desc);
create index submissions_user_problem_idx on public.submissions (user_id, problem, created_at desc);

alter table public.problems enable row level security;
alter table public.problem_lists enable row level security;
alter table public.submissions enable row level security;

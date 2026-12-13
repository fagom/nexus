-- AI-graded interview practice and the LLM provider switch.
-- LangGraph's own checkpoint tables are created by PostgresSaver.setup() at API start.

create table public.ai_settings (
  id          boolean primary key default true check (id),   -- a single row
  provider    text not null default 'anthropic' check (provider in ('anthropic','openai')),
  model       text not null default 'claude-sonnet-5-5',
  updated_at  timestamptz not null default now()
);
insert into public.ai_settings default values;

create table public.interview_prompts (
  id          text primary key,             -- 'sd/url-shortener'
  kind        text not null check (kind in ('system-design','ai-system-design')),
  title       text not null,
  level       text not null,
  lesson_id   text references public.lessons(id) on delete set null,
  body        jsonb not null,               -- prompt, scope notes, rubric (dimensions, weights, must-mention)
  sort        integer not null default 0
);

create table public.interview_sessions (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid not null references public.app_users(id) on delete cascade,
  prompt_id   text not null references public.interview_prompts(id) on delete cascade,
  status      text not null default 'active' check (status in ('active','graded','abandoned')),
  transcript  jsonb not null default '[]',
  answer      text not null default '',
  grade       jsonb,                         -- per-dimension scores, evidence, missing, level verdict, model answer
  score       numeric(4,2),
  provider    text,
  model       text,
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now()
);
create index interview_sessions_user_idx on public.interview_sessions (user_id, created_at desc);

alter table public.ai_settings enable row level security;
alter table public.interview_prompts enable row level security;
alter table public.interview_sessions enable row level security;

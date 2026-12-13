-- Nexus foundations: users, the seeded curriculum (tracks → modules → lessons, paths), and the learner's
-- own data (progress, notes, snippets, runs, bookmarks).
--
-- Everything is read and written by the Nexus API (services/api) over a direct Postgres connection.
-- RLS is on with no policies for anon/authenticated, so the PostgREST endpoint exposes nothing.

create extension if not exists pgcrypto;

-- ---------------------------------------------------------------- users ----

create table public.app_users (
  id              uuid primary key,
  username        text not null unique,
  email           text not null unique,
  password_hash   text,
  session_version integer not null default 0,
  created_at      timestamptz not null default now(),
  last_login_at   timestamptz,
  constraint app_users_username_chk check (username ~ '^[A-Za-z0-9_.-]{3,32}$')
);

-- With sign-in off (local, single user) the API acts as this fixed user.
insert into public.app_users (id, username, email)
values ('00000000-0000-0000-0000-000000000001', 'local', 'local@nexus.invalid');

-- ------------------------------------------------------------- curriculum --

create table public.tracks (
  id          text primary key,             -- 'system-design', 'ai-system-design'
  title       text not null,
  summary     text not null default '',
  sort        integer not null default 0
);

create table public.modules (
  id          text primary key,             -- '<track>/<module>'
  track_id    text not null references public.tracks(id) on delete cascade,
  slug        text not null,
  num         text not null,                -- '01'
  title       text not null,
  summary     text not null default '',
  color       text not null default 'blue',
  level       text not null,
  sort        integer not null default 0,
  unique (track_id, slug)
);

create table public.lessons (
  id          text primary key,             -- '<track>/<module>/<lesson>'
  module_id   text not null references public.modules(id) on delete cascade,
  slug        text not null,
  title       text not null,
  summary     text not null default '',
  level       text not null check (level in ('beginner','intermediate','advanced','staff')),
  minutes     integer not null default 10,
  status      text not null default 'stub' check (status in ('stub','ready')),
  sort        integer not null default 0,
  body        jsonb not null,               -- the whole lesson document (steps, scenes, code, videos …)
  updated_at  timestamptz not null default now(),
  unique (module_id, slug)
);
create index lessons_module_idx on public.lessons (module_id, sort);

create table public.paths (
  id          text primary key,             -- 'l3-junior', 'returning-senior-staff'
  title       text not null,
  level       text not null,
  summary     text not null default '',
  expectations jsonb not null default '[]', -- what interviewers expect at this level
  sort        integer not null default 0
);

create table public.path_items (
  path_id     text not null references public.paths(id) on delete cascade,
  position    integer not null,
  week        integer,
  kind        text not null check (kind in ('lesson','problem','milestone')),
  ref_id      text not null,
  note        text,
  primary key (path_id, position)
);

-- ------------------------------------------------------- learner's data ---

create table public.progress (
  user_id      uuid not null references public.app_users(id) on delete cascade,
  lesson_id    text not null references public.lessons(id) on delete cascade,
  status       text not null default 'started' check (status in ('started','completed')),
  step         integer not null default 0,
  confidence   integer check (confidence between 1 and 3),   -- 1 weak … 3 solid, for review scheduling
  updated_at   timestamptz not null default now(),
  completed_at timestamptz,
  primary key (user_id, lesson_id)
);

create table public.notes (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid not null references public.app_users(id) on delete cascade,
  lesson_id   text references public.lessons(id) on delete set null,
  body        text not null,
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now()
);
create index notes_user_idx on public.notes (user_id, updated_at desc);

create table public.snippets (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid not null references public.app_users(id) on delete cascade,
  title       text not null,
  language    text not null,
  code        text not null,
  stdin       text not null default '',
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now()
);
create index snippets_user_idx on public.snippets (user_id, updated_at desc);

create table public.runs (
  id          bigint generated always as identity primary key,
  user_id     uuid not null references public.app_users(id) on delete cascade,
  language    text not null,
  source      text not null default 'playground',   -- playground | lesson | problem
  exit_code   integer,
  timed_out   boolean not null default false,
  ms          integer not null,
  created_at  timestamptz not null default now()
);
create index runs_user_idx on public.runs (user_id, created_at desc);

create table public.bookmarks (
  user_id     uuid not null references public.app_users(id) on delete cascade,
  lesson_id   text not null references public.lessons(id) on delete cascade,
  created_at  timestamptz not null default now(),
  primary key (user_id, lesson_id)
);

alter table public.app_users enable row level security;
alter table public.tracks enable row level security;
alter table public.modules enable row level security;
alter table public.lessons enable row level security;
alter table public.paths enable row level security;
alter table public.path_items enable row level security;
alter table public.progress enable row level security;
alter table public.notes enable row level security;
alter table public.snippets enable row level security;
alter table public.runs enable row level security;
alter table public.bookmarks enable row level security;

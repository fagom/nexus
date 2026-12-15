-- One whiteboard per learner: the Excalidraw scene shown beside every page. `version` rises with each
-- save, so an older tab or device cannot overwrite newer drawings.
create table public.boards (
  user_id     uuid primary key references public.app_users(id) on delete cascade,
  scene       jsonb not null,
  version     integer not null default 1,
  updated_at  timestamptz not null default now()
);

alter table public.boards enable row level security;

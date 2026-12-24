-- The AI system design track became a reading course, and its classic ML lessons moved to a track of their
-- own (machine-learning). Lessons are seeded by id, so without this every learner's data on them would be
-- deleted by the next seed. On an empty database nothing here matches any row.

create temporary table moved (old text primary key, new text not null);
insert into moved values
    ('ai-system-design/ml-foundations/what-is-ml', 'machine-learning/ml-foundations/what-is-ml'),
    ('ai-system-design/ml-foundations/training-loop', 'machine-learning/ml-foundations/training-loop'),
    ('ai-system-design/ml-foundations/generalization', 'machine-learning/ml-foundations/generalization'),
    ('ai-system-design/ml-foundations/eval-metrics', 'machine-learning/ml-foundations/eval-metrics'),
    ('ai-system-design/deep-learning/neural-networks', 'machine-learning/deep-learning/neural-networks'),
    ('ai-system-design/deep-learning/embeddings', 'machine-learning/deep-learning/embeddings'),
    ('ai-system-design/deep-learning/attention', 'machine-learning/deep-learning/attention'),
    ('ai-system-design/deep-learning/transformers', 'machine-learning/deep-learning/transformers'),
    ('ai-system-design/deep-learning/tokenization', 'machine-learning/deep-learning/tokenization'),
    ('ai-system-design/ml-systems/ml-design-framework', 'machine-learning/ml-systems/ml-design-framework'),
    ('ai-system-design/ml-systems/feature-stores', 'machine-learning/ml-systems/feature-stores'),
    ('ai-system-design/ml-systems/training-pipelines', 'machine-learning/ml-systems/training-pipelines'),
    ('ai-system-design/ml-systems/recommenders-ranking', 'machine-learning/ml-systems/recommenders-ranking'),
    ('ai-system-design/ml-systems/ab-testing', 'machine-learning/ml-systems/ab-testing'),
    ('ai-system-design/ml-systems/drift-monitoring', 'machine-learning/ml-systems/drift-monitoring'),
    ('ai-system-design/ranking-scale/two-tower-retrieval', 'machine-learning/ranking-scale/two-tower-retrieval'),
    ('ai-system-design/ranking-scale/multi-task-ranking', 'machine-learning/ranking-scale/multi-task-ranking'),
    ('ai-system-design/ranking-scale/sequential-recommenders', 'machine-learning/ranking-scale/sequential-recommenders'),
    ('ai-system-design/ranking-scale/realtime-features', 'machine-learning/ranking-scale/realtime-features'),
    ('ai-system-design/ranking-scale/search-ranking', 'machine-learning/ranking-scale/search-ranking'),
    ('ai-system-design/ranking-scale/spam-bot-detection', 'machine-learning/ranking-scale/spam-bot-detection'),
    ('ai-system-design/ranking-scale/people-you-may-know', 'machine-learning/ranking-scale/people-you-may-know'),
    ('ai-system-design/ranking-scale/large-embedding-training', 'machine-learning/ranking-scale/large-embedding-training'),
    ('ai-system-design/ranking-scale/experimentation-platform', 'machine-learning/ranking-scale/experimentation-platform'),
    ('ai-system-design/llms/pretraining', 'machine-learning/training-at-scale/pretraining'),
    ('ai-system-design/llms/post-training', 'machine-learning/training-at-scale/post-training'),
    ('ai-system-design/llms/scaling-laws', 'machine-learning/training-at-scale/scaling-laws'),
    ('ai-system-design/llm-platform/moe-long-context', 'machine-learning/training-at-scale/moe-long-context'),
    ('ai-system-design/llm-platform/distributed-training', 'machine-learning/training-at-scale/distributed-training'),
    ('ai-system-design/llm-platform/gpu-cluster-scheduling', 'machine-learning/training-at-scale/gpu-cluster-scheduling'),
    ('ai-system-design/llm-platform/post-training-pipeline', 'machine-learning/training-at-scale/post-training-pipeline'),
    ('ai-system-design/ai-case-studies/recommendation-feed', 'machine-learning/ml-case-studies/recommendation-feed'),
    ('ai-system-design/ai-case-studies/ad-click-prediction', 'machine-learning/ml-case-studies/ad-click-prediction'),
    ('ai-system-design/ai-case-studies/fraud-detection', 'machine-learning/ml-case-studies/fraud-detection'),
    ('ai-system-design/ai-case-studies/content-moderation', 'machine-learning/ml-case-studies/content-moderation');

-- Replaced by a new lesson on the same subject. Progress starts afresh there, because the text is new;
-- notes, bookmarks and planned study days follow.
create temporary table replaced (old text primary key, new text not null);
insert into replaced values
    ('ai-system-design/rag/why-rag', 'ai-system-design/retrieval/why-retrieval'),
    ('ai-system-design/rag/chunking', 'ai-system-design/retrieval/parsing-and-chunking'),
    ('ai-system-design/rag/vector-search', 'ai-system-design/retrieval/vector-search'),
    ('ai-system-design/rag/hybrid-search', 'ai-system-design/retrieval/hybrid-and-reranking'),
    ('ai-system-design/rag/reranking', 'ai-system-design/retrieval/hybrid-and-reranking'),
    ('ai-system-design/rag/rag-evals', 'ai-system-design/retrieval/measuring-retrieval'),
    ('ai-system-design/agents/tool-calling', 'ai-system-design/building-agents/tools-and-mcp'),
    ('ai-system-design/agents/agent-loops', 'ai-system-design/building-agents/workflow-or-agent'),
    ('ai-system-design/agents/mcp', 'ai-system-design/building-agents/tools-and-mcp'),
    ('ai-system-design/agents/memory', 'ai-system-design/building-agents/agent-memory'),
    ('ai-system-design/agents/multi-agent', 'ai-system-design/building-agents/several-agents'),
    ('ai-system-design/agents/sandboxing', 'ai-system-design/safety-and-security/sandboxes-and-privilege'),
    ('ai-system-design/llms/sampling-decoding', 'ai-system-design/how-models-work/sampling'),
    ('ai-system-design/llms/context-windows', 'ai-system-design/building-agents/context-engineering'),
    ('ai-system-design/llms/reasoning-models', 'ai-system-design/how-models-work/reasoning-and-effort'),
    ('ai-system-design/inference/inference-basics', 'ai-system-design/serving-models/prefill-decode-and-kv-cache'),
    ('ai-system-design/inference/kv-cache', 'ai-system-design/serving-models/prefill-decode-and-kv-cache'),
    ('ai-system-design/inference/batching', 'ai-system-design/serving-models/continuous-batching'),
    ('ai-system-design/inference/quantization', 'ai-system-design/serving-models/quantization'),
    ('ai-system-design/inference/speculative-decoding', 'ai-system-design/serving-models/speculative-decoding'),
    ('ai-system-design/inference/gpu-memory-cost', 'ai-system-design/serving-models/gpu-sizing-and-cost'),
    ('ai-system-design/fine-tuning/when-to-fine-tune', 'ai-system-design/adapting-models/when-to-fine-tune'),
    ('ai-system-design/fine-tuning/lora-peft', 'ai-system-design/adapting-models/lora-and-distillation'),
    ('ai-system-design/fine-tuning/distillation', 'ai-system-design/adapting-models/lora-and-distillation'),
    ('ai-system-design/evals-safety/llm-evals', 'ai-system-design/evals-and-observability/error-analysis'),
    ('ai-system-design/evals-safety/llm-as-judge', 'ai-system-design/evals-and-observability/models-as-judges'),
    ('ai-system-design/evals-safety/hallucination', 'ai-system-design/safety-and-security/hallucination-and-grounding'),
    ('ai-system-design/evals-safety/prompt-injection', 'ai-system-design/safety-and-security/prompt-injection'),
    ('ai-system-design/evals-safety/guardrails-monitoring', 'ai-system-design/safety-and-security/guardrails-and-privacy'),
    ('ai-system-design/ai-case-studies/chatgpt-assistant', 'ai-system-design/ai-designs/support-assistant'),
    ('ai-system-design/ai-case-studies/enterprise-rag', 'ai-system-design/ai-designs/enterprise-search'),
    ('ai-system-design/ai-case-studies/code-assistant', 'ai-system-design/ai-designs/coding-agent'),
    ('ai-system-design/ai-case-studies/coding-agent', 'ai-system-design/ai-designs/coding-agent'),
    ('ai-system-design/ai-case-studies/llm-gateway', 'ai-system-design/ai-designs/llm-gateway'),
    ('ai-system-design/llm-platform/inference-platform', 'ai-system-design/serving-models/gpu-sizing-and-cost'),
    ('ai-system-design/llm-platform/request-scheduling', 'ai-system-design/serving-models/prefix-aware-routing'),
    ('ai-system-design/llm-platform/eval-platform', 'ai-system-design/evals-and-observability/observability'),
    ('ai-system-design/llm-platform/agent-platform', 'ai-system-design/building-agents/durable-agents'),
    ('ai-system-design/llm-platform/context-engineering', 'ai-system-design/building-agents/context-engineering'),
    ('ai-system-design/llm-platform/vector-db-at-scale', 'ai-system-design/retrieval/vector-search'),
    ('ai-system-design/llm-platform/ai-answer-search', 'ai-system-design/ai-designs/deep-research-agent');

-- 1. Create the rows that the data below will point to. The seed fills in their real content.
create temporary table target as
  select m.new as id, l.title, l.summary, l.level, l.minutes, l.status, l.body
    from moved m join public.lessons l on l.id = m.old
  union all
  select distinct on (r.new) r.new, l.title, l.summary, l.level, l.minutes, l.status, l.body
    from replaced r join public.lessons l on l.id = r.old;

insert into public.tracks (id, title, sort)
  select 'machine-learning', 'Machine Learning System Design', 99 where exists (select 1 from target)
  on conflict (id) do nothing;
insert into public.modules (id, track_id, slug, num, title, level)
  select distinct split_part(id, '/', 1) || '/' || split_part(id, '/', 2), split_part(id, '/', 1),
         split_part(id, '/', 2), '00', split_part(id, '/', 2), 'intermediate' from target
  on conflict (id) do nothing;
insert into public.lessons (id, module_id, slug, title, summary, level, minutes, status, body)
  select id, split_part(id, '/', 1) || '/' || split_part(id, '/', 2), split_part(id, '/', 3),
         title, summary, level, minutes, status, body from target
  on conflict (id) do nothing;

-- 2. Moved lessons keep everything.
update public.progress x set lesson_id = m.new from moved m where x.lesson_id = m.old;
create temporary table moved_labs as
  select m.old, m.new from moved m
  union all values
    ('ai-system-design/ml-foundations/_project', 'machine-learning/ml-foundations/_project'),
    ('ai-system-design/deep-learning/_project', 'machine-learning/deep-learning/_project'),
    ('ai-system-design/ml-systems/_project', 'machine-learning/ml-systems/_project'),
    ('ai-system-design/ranking-scale/_project', 'machine-learning/ranking-scale/_project');
insert into public.labs (id, module_id, lesson_id, title, minutes, sort, body)
  select m.new, split_part(m.new, '/', 1) || '/' || split_part(m.new, '/', 2),
         case when l.lesson_id is null then null else m.new end, l.title, l.minutes, l.sort, l.body
    from moved_labs m join public.labs l on l.id = m.old
  on conflict (id) do nothing;
update public.lab_progress x set lab_id = m.new from moved_labs m where x.lab_id = m.old;

-- 3. Notes and bookmarks follow to the new lesson in both cases.
create temporary table renamed as select * from moved union all select * from replaced;
update public.notes x set lesson_id = r.new from renamed r where x.lesson_id = r.old;
insert into public.bookmarks (user_id, lesson_id, created_at)
  select b.user_id, r.new, min(b.created_at) from public.bookmarks b join renamed r on r.old = b.lesson_id
   group by b.user_id, r.new
  on conflict do nothing;

-- 4. Study plans. Two old lessons can now be one: keep the first planned day of each.
update public.plan_items x set ref_id = m.new from moved_labs m where x.kind = 'lab' and x.ref_id = m.old;
delete from public.plan_items where kind = 'lab' and ref_id like 'ai-system-design/%' and status = 'todo';
update public.plan_items x set ref_id = r.new, title = l.title
  from renamed r join public.lessons l on l.id = r.new
 where x.kind in ('lesson', 'review') and x.ref_id = r.old;
delete from public.plan_items x using public.plan_items y
 where x.kind = 'lesson' and y.kind = 'lesson' and x.plan_id = y.plan_id and x.ref_id = y.ref_id
   and x.ref_id like 'ai-system-design/%' and x.status = 'todo' and x.id <> y.id
   and (y.status <> 'todo' or (y.day, y.position, y.id) < (x.day, x.position, x.id));
delete from public.plan_items x using public.plan_items y
 where x.kind = 'review' and y.kind = 'review' and x.plan_id = y.plan_id and x.ref_id = y.ref_id
   and x.ref_id like 'ai-system-design/%' and x.status = 'todo' and y.day = x.day and y.id < x.id;
update public.study_plans
   set settings = jsonb_set(settings, '{tracks}', (settings->'tracks') || '["machine-learning"]')
 where settings->'tracks' ? 'ai-system-design' and not settings->'tracks' ? 'machine-learning';

drop table moved, replaced, target, moved_labs, renamed;

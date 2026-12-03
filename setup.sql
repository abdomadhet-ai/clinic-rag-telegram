-- Run once in the Supabase SQL Editor.
-- Requires an existing `businesses` table with a bigint `id`.

create extension if not exists vector;

create table if not exists documents (
  id          bigint generated always as identity primary key,
  business_id bigint not null references businesses(id) on delete cascade,
  source      text not null,
  content     text not null,
  embedding   vector(1536) not null,  -- text-embedding-3-small
  created_at  timestamptz not null default now()
);

create index if not exists documents_business_id_idx on documents (business_id);

-- No policies: only the service_role key (used by the backend) can access the table.
alter table documents enable row level security;

-- Returns the closest chunks for one business, ordered by cosine similarity.
create or replace function match_documents(
  query_embedding    vector(1536),
  filter_business_id bigint,
  match_count        int default 3
)
returns table (
  id         bigint,
  source     text,
  content    text,
  similarity float
)
language sql stable
as $$
  select
    d.id,
    d.source,
    d.content,
    1 - (d.embedding <=> query_embedding) as similarity
  from documents d
  where d.business_id = filter_business_id
  order by d.embedding <=> query_embedding
  limit match_count;
$$;

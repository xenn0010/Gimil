-- Enable pgvector extension for semantic search
create extension if not exists vector;

-- 1. Discovered Workflows: The manual processes we find
create table public.discovered_workflows (
  id uuid primary key default gen_random_uuid(),
  created_at timestamp with time zone default timezone('utc'::text, now()) not null,
  name text not null,
  description text,
  raw_commands text[], -- Array of commands found
  detected_files text[], -- Files involved in this workflow
  embedding vector(1536) -- For semantic search
);

-- 2. Sandbox Experiments: The trial and error process
create table public.sandbox_experiments (
  id uuid primary key default gen_random_uuid(),
  created_at timestamp with time zone default timezone('utc'::text, now()) not null,
  workflow_id uuid references public.discovered_workflows(id),
  attempt_number integer not null,
  repro_script text not null, -- The script we tried to run
  success boolean default false,
  stdout text,
  stderr text,
  feedback text -- AI's analysis of why it failed or succeeded
);

-- 3. Generated MCP Servers: The final product available to other agents
create table public.mcp_servers (
  id uuid primary key default gen_random_uuid(),
  created_at timestamp with time zone default timezone('utc'::text, now()) not null,
  workflow_id uuid references public.discovered_workflows(id),
  name text not null unique,
  description text,
  server_code text not null, -- The Python FastMCP code
  tool_schema jsonb not null, -- The JSON schema of tools exposed
  deployment_url text -- URL where this MCP server is running (if deployed)
);

-- Enable Row Level Security (RLS) basics
alter table public.discovered_workflows enable row level security;
alter table public.sandbox_experiments enable row level security;
alter table public.mcp_servers enable row level security;

-- Allow public access for this prototype (can be locked down later)
create policy "Allow public access workflows" on public.discovered_workflows for all using (true);
create policy "Allow public access experiments" on public.sandbox_experiments for all using (true);
create policy "Allow public access servers" on public.mcp_servers for all using (true);

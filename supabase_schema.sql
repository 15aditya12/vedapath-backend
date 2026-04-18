-- VedaPath Supabase Schema
-- Run this in Supabase SQL Editor

-- Users table (extends Supabase auth.users)
create table public.profiles (
  id uuid references auth.users(id) on delete cascade primary key,
  name text default 'Devotee',
  language text default 'hi',
  scripture_focus text default 'All',
  notifications_enabled boolean default true,
  created_at timestamptz default now()
);

-- Subscription / trial tracking
create table public.subscriptions (
  id uuid default gen_random_uuid() primary key,
  user_id uuid references auth.users(id) on delete cascade unique,
  trial_start timestamptz default now(),
  trial_end timestamptz default (now() + interval '7 days'),
  is_subscribed boolean default false,
  subscription_start timestamptz,
  subscription_end timestamptz,
  razorpay_subscription_id text,
  plan text default 'free_trial',   -- free_trial | pro
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- Chat history
create table public.chat_history (
  id uuid default gen_random_uuid() primary key,
  user_id uuid references auth.users(id) on delete cascade,
  role text not null check (role in ('user', 'assistant')),
  content text not null,
  scripture_filter text default 'All',
  created_at timestamptz default now()
);

-- Meditation sessions
create table public.meditation_sessions (
  id uuid default gen_random_uuid() primary key,
  user_id uuid references auth.users(id) on delete cascade,
  session_type text not null,
  duration_minutes integer not null,
  completed_at timestamptz default now()
);

-- Prayer completions
create table public.prayer_completions (
  id uuid default gen_random_uuid() primary key,
  user_id uuid references auth.users(id) on delete cascade,
  prayer_id text not null,
  completed_at date default current_date,
  unique(user_id, prayer_id, completed_at)
);

-- RLS (Row Level Security) — har user sirf apna data dekhe
alter table public.profiles enable row level security;
alter table public.subscriptions enable row level security;
alter table public.chat_history enable row level security;
alter table public.meditation_sessions enable row level security;
alter table public.prayer_completions enable row level security;

create policy "Users can view own profile" on public.profiles for select using (auth.uid() = id);
create policy "Users can update own profile" on public.profiles for update using (auth.uid() = id);
create policy "Users can insert own profile" on public.profiles for insert with check (auth.uid() = id);

create policy "Users can view own subscription" on public.subscriptions for select using (auth.uid() = user_id);

create policy "Users can view own chat" on public.chat_history for select using (auth.uid() = user_id);
create policy "Users can insert own chat" on public.chat_history for insert with check (auth.uid() = user_id);
create policy "Users can delete own chat" on public.chat_history for delete using (auth.uid() = user_id);

create policy "Users can view own meditation" on public.meditation_sessions for select using (auth.uid() = user_id);
create policy "Users can insert own meditation" on public.meditation_sessions for insert with check (auth.uid() = user_id);

create policy "Users can view own prayers" on public.prayer_completions for select using (auth.uid() = user_id);
create policy "Users can insert own prayers" on public.prayer_completions for insert with check (auth.uid() = user_id);

-- Auto-create profile + subscription when user signs up
create or replace function public.handle_new_user()
returns trigger as $$
begin
  insert into public.profiles (id, name)
  values (new.id, coalesce(new.raw_user_meta_data->>'name', 'Devotee'));

  insert into public.subscriptions (user_id)
  values (new.id);

  return new;
end;
$$ language plpgsql security definer;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

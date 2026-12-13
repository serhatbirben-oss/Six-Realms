-- Run this once in the Supabase SQL Editor for the Six Realms community.

create table if not exists public.profiles (
  id uuid primary key references auth.users (id) on delete cascade,
  username text not null check (char_length(username) between 3 and 24),
  created_at timestamptz not null default now()
);

create unique index if not exists profiles_username_case_insensitive
  on public.profiles (lower(username));

create or replace function public.create_profile_for_new_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
declare
  chosen_username text;
begin
  chosen_username := trim(coalesce(new.raw_user_meta_data ->> 'username', split_part(new.email, '@', 1)));
  if char_length(chosen_username) < 3 or char_length(chosen_username) > 24 then
    raise exception 'Username must be between 3 and 24 characters';
  end if;
  insert into public.profiles (id, username) values (new.id, chosen_username);
  return new;
end;
$$;

drop trigger if exists on_auth_user_created_profile on auth.users;
create trigger on_auth_user_created_profile
after insert on auth.users
for each row execute procedure public.create_profile_for_new_user();

alter table public.profiles enable row level security;
drop policy if exists "Profiles are publicly readable" on public.profiles;
create policy "Profiles are publicly readable"
  on public.profiles for select using (true);
drop policy if exists "Users can update their own profile" on public.profiles;
create policy "Users can update their own profile"
  on public.profiles for update to authenticated using (auth.uid() = id) with check (auth.uid() = id);
grant select on public.profiles to anon, authenticated;
grant update on public.profiles to authenticated;

create table if not exists public.community_posts (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users (id) on delete cascade,
  username text not null check (char_length(username) between 3 and 24),
  title text not null check (char_length(title) between 1 and 100),
  description text not null default '' check (char_length(description) <= 1200),
  image_path text not null,
  created_at timestamptz not null default now()
);

create index if not exists community_posts_created_at_desc
  on public.community_posts (created_at desc);

alter table public.community_posts enable row level security;
drop policy if exists "Anyone can read community posts" on public.community_posts;
create policy "Anyone can read community posts"
  on public.community_posts for select using (true);
drop policy if exists "Signed-in users can create their own posts" on public.community_posts;
create policy "Signed-in users can create their own posts"
  on public.community_posts for insert to authenticated
  with check (
    auth.uid() = user_id
    and exists (
      select 1 from public.profiles
      where profiles.id = auth.uid() and profiles.username = community_posts.username
    )
  );
drop policy if exists "Users can delete their own posts" on public.community_posts;
create policy "Users can delete their own posts"
  on public.community_posts for delete to authenticated
  using (auth.uid() = user_id);
grant select on public.community_posts to anon, authenticated;
grant insert, delete on public.community_posts to authenticated;

do $$
begin
  if exists (select 1 from pg_publication where pubname = 'supabase_realtime')
     and not exists (
       select 1 from pg_publication_tables
       where pubname = 'supabase_realtime' and schemaname = 'public' and tablename = 'community_posts'
     ) then
    alter publication supabase_realtime add table public.community_posts;
  end if;
end;
$$;

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('community-art', 'community-art', true, 8388608, array['image/jpeg', 'image/png', 'image/webp'])
on conflict (id) do update set
  public = excluded.public,
  file_size_limit = excluded.file_size_limit,
  allowed_mime_types = excluded.allowed_mime_types;

drop policy if exists "Community artwork is publicly viewable" on storage.objects;
create policy "Community artwork is publicly viewable"
  on storage.objects for select
  using (bucket_id = 'community-art');
drop policy if exists "Signed-in users upload to their own folder" on storage.objects;
create policy "Signed-in users upload to their own folder"
  on storage.objects for insert to authenticated
  with check (bucket_id = 'community-art' and (storage.foldername(name))[1] = auth.uid()::text);
drop policy if exists "Users delete artwork from their own folder" on storage.objects;
create policy "Users delete artwork from their own folder"
  on storage.objects for delete to authenticated
  using (bucket_id = 'community-art' and (storage.foldername(name))[1] = auth.uid()::text);

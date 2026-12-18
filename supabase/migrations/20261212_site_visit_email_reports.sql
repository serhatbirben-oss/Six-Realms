-- Anonymous, aggregate-only daily page-view counts for the email digest.
-- No IP address, account id, user agent, or per-visitor identifier is stored.

create table if not exists public.site_visit_daily (
  visit_date date not null,
  page_path text not null check (page_path in ('/', '/credits/', '/dice/', '/community/', '/en/', '/tr/')),
  site_language text not null check (site_language in ('tr', 'en')),
  page_views bigint not null default 0 check (page_views >= 0),
  primary key (visit_date, page_path, site_language)
);

alter table public.site_visit_daily enable row level security;
revoke all on public.site_visit_daily from public, anon, authenticated;
grant all on public.site_visit_daily to service_role;

create or replace function public.record_site_visit(p_page_path text, p_site_language text)
returns void
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
  if p_page_path not in ('/', '/credits/', '/dice/', '/community/', '/en/', '/tr/') then
    raise exception 'Unsupported page path';
  end if;
  if p_site_language not in ('tr', 'en') then
    raise exception 'Unsupported site language';
  end if;

  insert into public.site_visit_daily (visit_date, page_path, site_language, page_views)
  values ((now() at time zone 'Europe/Istanbul')::date, p_page_path, p_site_language, 1)
  on conflict (visit_date, page_path, site_language)
  do update set page_views = public.site_visit_daily.page_views + 1;
end;
$$;

revoke all on function public.record_site_visit(text, text) from public, anon, authenticated;
grant execute on function public.record_site_visit(text, text) to service_role;

create table if not exists public.site_visit_email_reports (
  report_date date primary key,
  status text not null check (status in ('sending', 'sent')),
  created_at timestamptz not null default now(),
  sent_at timestamptz
);

alter table public.site_visit_email_reports enable row level security;
revoke all on public.site_visit_email_reports from public, anon, authenticated;
grant all on public.site_visit_email_reports to service_role;

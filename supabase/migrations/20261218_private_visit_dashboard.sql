-- Private read-only dashboard for the site owner. Only this email can call the RPC.
create or replace function public.get_private_site_visit_summary()
returns table (
  visit_date date,
  page_path text,
  site_language text,
  page_views bigint
)
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
  if auth.uid() is null
     or lower(coalesce(auth.jwt() ->> 'email', '')) <> 'serhatbirben@gmail.com' then
    raise exception 'Not authorized' using errcode = '42501';
  end if;

  return query
  select visits.visit_date, visits.page_path, visits.site_language, visits.page_views
  from public.site_visit_daily as visits
  where visits.visit_date >= (now() at time zone 'Europe/Istanbul')::date - 29
  order by visits.visit_date desc, visits.page_views desc, visits.page_path asc;
end;
$$;

revoke all on function public.get_private_site_visit_summary() from public, anon;
grant execute on function public.get_private_site_visit_summary() to authenticated;

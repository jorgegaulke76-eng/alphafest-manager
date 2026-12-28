-- Executar em uma transação. Preserva as regras e os eventos anteriores.
alter table public.site_metrics_events
  add constraint site_metrics_events_event_type_next check (
    event_type in ('page_view','product_open','whatsapp_click','search','gallery_open','occasion_filter','category_filter')
    or (event_type = 'home_highlight_click' and page_path = '/'
        and event_context in ('criae','estudio-3d','arquivos-digitais'))
  ) not valid;
alter table public.site_metrics_events validate constraint site_metrics_events_event_type_next;
alter table public.site_metrics_events drop constraint site_metrics_events_event_type_check;
alter table public.site_metrics_events rename constraint site_metrics_events_event_type_next to site_metrics_events_event_type_check;

-- O novo evento só recebe o código da chamada e o identificador já usado no site.
-- Nenhuma permissão de leitura é concedida.
create policy public_insert_home_highlight on public.site_metrics_events
  for insert to anon, authenticated
  with check (
    event_type = 'home_highlight_click' and page_path = '/'
    and event_context in ('criae','estudio-3d','arquivos-digitais')
    and created_at = now() and length(client_id) <= 100
    and product_name = '' and referrer = '' and session_id = ''
    and city = '' and region = '' and country = '' and device_type = '' and browser = ''
    and traffic_source = '' and utm_source = '' and utm_medium = '' and utm_campaign = '' and entry_path = ''
  );

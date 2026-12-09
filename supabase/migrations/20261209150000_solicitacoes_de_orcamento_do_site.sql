create table public.site_quote_receipts (
    codigo text primary key,
    assinatura text not null,
    contato_hash text not null,
    recebido_em timestamptz not null default now()
);

alter table public.site_quote_receipts enable row level security;
revoke all on public.site_quote_receipts from public, anon, authenticated;
grant select, insert on public.site_quote_receipts to service_role;
create index site_quote_receipts_recebido_em on public.site_quote_receipts (recebido_em);

create function public.receber_orcamento_site(p_solicitacao jsonb)
returns text
language plpgsql
security invoker
set search_path = pg_catalog, public
as $$
declare
    codigo_site text := p_solicitacao #>> '{origem,codigo}';
    assinatura_site text := encode(sha256(convert_to(p_solicitacao::text, 'UTF8')), 'hex');
    contato_site text := encode(sha256(convert_to(p_solicitacao ->> 'whatsapp', 'UTF8')), 'hex');
    horario timestamp := now() at time zone 'America/Sao_Paulo';
    momento text := to_char(horario, 'DD/MM/YYYY HH24:MI');
    proposta jsonb;
    assinatura_anterior text;
    envios_contato bigint;
    envios_hora bigint;
    envios_dia bigint;
    historico jsonb;
begin
    if codigo_site is null or codigo_site !~ '^AF-[A-F0-9]{16}$'
       or contato_site is null or jsonb_typeof(p_solicitacao -> 'itens') is distinct from 'array' then
        return 'invalido';
    end if;

    perform pg_advisory_xact_lock(hashtext('alphafest.receber_orcamento_site'));
    select r.assinatura into assinatura_anterior from public.site_quote_receipts r where r.codigo = codigo_site;
    if found then
        return case when assinatura_anterior = assinatura_site then 'recebido' else 'conflito' end;
    end if;

    select count(*) filter (where r.contato_hash = contato_site and r.recebido_em > now() - interval '1 hour'),
           count(*) filter (where r.recebido_em > now() - interval '1 hour'),
           count(*)
    into envios_contato, envios_hora, envios_dia
    from public.site_quote_receipts r
    where r.recebido_em > now() - interval '1 day';

    if envios_contato >= 6 or envios_hora >= 100 or envios_dia >= 300 then
        return 'limite';
    end if;

    select a.value into historico
    from public.app_data a where a.key = 'historico_orcamentos'
    for update;
    if jsonb_typeof(historico) is distinct from 'array' then
        return 'indisponivel';
    end if;

    if exists (
        select from jsonb_array_elements(historico) as h(proposta)
        where h.proposta #>> '{origem_site,codigo}' = codigo_site
    ) then
        return 'conflito';
    end if;

    proposta := jsonb_build_object(
        'numero_proposta', 'PROP-' || to_char(horario, 'YYYYMMDDHH24MISSUS') || '-' || codigo_site,
        'data_geracao', to_char(horario, 'DD/MM/YYYY'),
        'data_entrega', coalesce(p_solicitacao ->> 'data_desejada', ''),
        'atualizado_em', momento,
        'cliente_nome', p_solicitacao ->> 'nome',
        'cliente', p_solicitacao ->> 'nome',
        'whatsapp', p_solicitacao ->> 'whatsapp',
        'cliente_wa', p_solicitacao ->> 'whatsapp',
        'evento', '',
        'briefing_origem', 'Solicitação recebida pelo site' || chr(10) || chr(10) || (p_solicitacao ->> 'mensagem'),
        'origem_site', p_solicitacao -> 'origem',
        'site_revisao_pendente', true,
        'itens', p_solicitacao -> 'itens',
        'subtotal', 0,
        'desconto', 0,
        'valor_total', 0,
        'aprovado', false,
        'pago', false,
        'pronto', false,
        'entregue', false,
        'timeline', jsonb_build_array(jsonb_build_object(
            'data', momento, 'descricao', 'Solicitação recebida pelo site', 'usuario', 'Site AlphaFest'
        ))
    );

    insert into public.site_quote_receipts (codigo, assinatura, contato_hash)
    values (codigo_site, assinatura_site, contato_site);
    update public.app_data
    set value = jsonb_build_array(proposta) || historico, updated_at = clock_timestamp()
    where key = 'historico_orcamentos';
    return 'recebido';
end;
$$;

revoke all on function public.receber_orcamento_site(jsonb) from public, anon, authenticated;
grant execute on function public.receber_orcamento_site(jsonb) to service_role;

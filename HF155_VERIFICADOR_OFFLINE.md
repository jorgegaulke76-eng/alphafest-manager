# HF155 — Verificador offline de cópias (NÃO ativado)

## O que foi implementado
O módulo `verificador_backup_hf155.py` confere, exclusivamente em arquivos já presentes num diretório local autorizado, a correspondência de SHA-256 com um manifesto JSON. Exige pelo menos um arquivo declarado `postgresql` e um `storage`; rejeita hashes divergentes, caminhos absolutos, travessia de diretórios, links simbólicos e caminhos duplicados.

O teste só utiliza dados sintéticos. **Não existe neste PR um executor de dump, uma cópia de objetos do Storage ou um envio para serviço externo.**

## Formato ilustrativo do manifesto
```json
{
  "versao": 1,
  "arquivos": [
    {"caminho": "db.dump", "tipo": "postgresql", "sha256": "64 caracteres hexadecimais minúsculos"},
    {"caminho": "objetos/exemplo.bin", "tipo": "storage", "sha256": "64 caracteres hexadecimais minúsculos"}
  ]
}
```

Use hashes reais de arquivos locais; o exemplo não constitui um manifesto válido por si só.

## Limitações de segurança
- Este é apenas um cheque de *integridade relativa ao manifesto*. Um manifesto manipulado pode trazer hashes correspondentes a arquivos ruins. É necessário autenticar o manifesto e proteger os arquivos e o destino.
- Não verifica completude do banco, todos os buckets, todos os objetos ou restauração de serviços; um único arquivo Storage pode satisfazer o requisito mínimo de tipo.
- Não valida criptografia, retenção, segurança das credenciais, destino externo, nem isolamento do ambiente de testes.
- Não deve ser usado para afirmar proteção integral da AlphaFest ou marcar backup como restaurável.
- Cópias reais devem residir em armazenamento privado independente do GitHub; nenhum dado de clientes deve ir para issues, Actions Artifacts públicos ou logs.
- Antes de produzir qualquer backup de produção, definir executor com credenciais restritas, criptografia autenticada, destino seguro e teste de restauração isolado.

## Estado confirmado em 01/12/2026
O repositório continua público e a branch main não estava protegida na última consulta; o workflow HF86 mantém seu bloqueio. O Supabase da organização AlphaFest foi verificado no plano Free. O último backup interno registrado continua sendo de 08/09/2026. A HF155 não altera esses fatos.

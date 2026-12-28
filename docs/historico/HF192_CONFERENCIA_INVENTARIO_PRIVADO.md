# HF192 — comparar identidade de tabelas e objetos do backup

A HF192 acrescenta **somente ferramenta offline**, sem executar exportacao do
Supabase, decifragem, restauro, deploy ou ligacao a um destino remoto.

## Problema resolvido

Contagens iguais entre duas copias podem esconder um objeto Storage trocado,
faltando ou uma tabela diferente. A HF192 compara a **identidade** das tabelas,
buckets e objetos por HMAC opaco; compara a contagem de linhas declarada por
tabela e, por objeto, o tamanho e o SHA-256 dos bytes reais, quando
esses dados forem obtidos por executores confiaveis.

## Geracao dos dois inventarios (ainda NAO implementada/ativada)

Um processo privado, com permissão adequada, precisa gerar:

- `origem.json`: inventario completo da origem em instante coerente com a
  criacao do backup;
- `copia.json`: inventario obtido **independentemente** da copia
  descriptografada/restaurada em ambiente isolado;
- os dois devem usar o mesmo `snapshot` de 64 hex e a mesma chave HMAC
  mantida fora do pacote; IDs HMAC sobre identificadores canonicos de
  tabela/bucket/objeto. Nunca usar SHA-256 simples de nome de cliente ou arquivo
  como identidade publica. Guardar ambos em pasta privada.

Formato sintetico simplificado:

```json
{
  "versao": 1,
  "papel": "origem",
  "snapshot": "0000000000000000000000000000000000000000000000000000000000000000",
  "itens": [
    {"tipo": "tabela", "id_hmac": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "linhas": 45},
    {"tipo": "bucket", "id_hmac": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"},
    {"tipo": "objeto", "id_hmac": "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc", "bucket_hmac": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb", "bytes": 123, "sha256": "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"}
  ]
}
```

O inventario restaurado muda apenas `papel` para `copia`, e reflete
as leituras reais realizadas nesse outro ambiente.

## Comando de comparacao

```bash
python scripts/comparar_inventarios_backup_hf192.py /privado/origem.json /privado/copia.json --tabelas 2 --buckets 3 --objetos 543
```

Os valores acima sao APENAS exemplo; coletar contagens atuais e independentes
na janela de backup, inclusive quantidade correta de tabelas a incluir. O
verificador recusa totais negativos, arquivos simbólicos, JSON incompleto e
identificadores duplicados. Nao imprime nome de arquivo, pessoa ou tabela.

## Limites essenciais

- `origem.json` e `copia.json` ainda nao sao gerados por nenhum processo HF192.
- Comparacao de dados **declarados** nao autentica origem, qualidade dos dumps
  nem prova que a restauracao do aplicativo funciona.
- O HMAC sobre IDs exige chave privada gerenciada por executor confiavel;
  o script **nao** calcula identidades, para nao carregar segredos nele.
- A igualdade de quantidade de linhas nao garante que as linhas sejam iguais.
- SHA-256 dos objetos e valido apenas quando calculado sobre os bytes **reais**.
- Supabase Storage exige backup dos bytes: metadados de storage.objects nao
  representam os arquivos em si.
- Os inventarios devem ter protecao de integridade e autenticidade do fluxo
  privado (HF191 cuida do manifesto principal, nao destes dois JSONs).
- `restauracao_comprovada` e sempre `false`. Um teste real deve inspecionar
  estrutura, linhas de dados, roles, permissoes e objetos num projeto isolado.
- Nao subir inventarios reais, segredos, arquivos 3D ou backups ao GitHub.
- A rotina HF86 continua bloqueada no repositorio publico.

Referencias: HF190_VALIDACAO_RECUPERACAO_EXTERNA.md e
HF191_MANIFESTO_AUTENTICADO.md.

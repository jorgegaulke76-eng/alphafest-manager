# HF201 — prova de circuito local com `age` e dados fictícios

## Escopo entregue

Teste de integração real, em runner Linux isolado, conectando:

1. HF200 — dois buckets fictícios (incluindo um vazio), três arquivos SQL
   fictícios e um objeto binário fictício em `tar` privados;
2. HF196 — cifragem dos três pacotes por `age` real, com chaves temporárias
   geradas por `age-keygen`;
3. `age --decrypt` — recuperação de bytes idênticos aos `tar` originais;
4. leitura de cada `tar` **em memória, sem extrair caminhos em disco**,
   verificando os SQLs, objetos, nomes e hashes de teste;
5. HF190 — verificação de tamanho/SHA-256 do pacote cifrado e detecção de
   adulteração posterior no arquivo.

O teste usa somente dados gerados durante a execução do GitHub Actions e
não requer Secrets reais. Não executa nenhum processo no Supabase.

## Limitações que não devem ser confundidas com recuperação

**O êxito desse teste NÃO é um backup recuperável do Manager.**
Não testa restauração do PostgreSQL, auth, roles reais, permissões, objetos
verdadeiros, Storage real, dados da empresa, consistência de snapshot,
destino externo, nem recuperação da aplicação em homologação.

A HF200 ainda lê o SQL e os bytes de todos os objetos na memória de uma vez.
Essa limitação impede considerar o fluxo pronto para arquivos grandes ou
para um catálogo real volumoso; uma evolução em streaming e limites de
recursos deverá preceder utilização real.

A autenticação do manifesto (HF191) e a guarda de chaves devem ser
executadas em ambiente privado e confiável. A HF86 continua bloqueada
enquanto o repositório for público.

O teste é executado por `.github/workflows/hf201-ciclo-age.yml` com `age`
e `age-keygen` instalados, e falha se essas ferramentas não existirem.
Não cria rotinas agendadas nem utiliza serviços pagos.

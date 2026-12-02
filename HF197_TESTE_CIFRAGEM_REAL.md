# HF197 — validação real de cifragem e descriptografia age

**Escopo:** teste criptográfico real no CI sobre dados sintéticos criados no
próprio runner. Nenhuma informação de cliente, segredo real, Supabase ou Storage
da empresa é usada.

## O que o teste realmente comprova

1. Um par de chaves descartável é criado com `age-keygen` em diretório privado.
2. O empacotador HF196 cifra um SQL fictício e um objeto binário fictício usando
   a implementação real de `age`, não uma simulação.
3. O teste confere o cabeçalho age, bytes do manifesto e hashes SHA-256 cifrados.
4. Decifra os dois arquivos com a identidade temporária e compara exatamente
   os bytes com os arquivos sintéticos originais.
5. Tenta decifrar com identidade incorreta e com ciphertext alterado;
   ambas as operações devem falhar.
6. A chave privada usada é descartada no final da execução e não é enviada
   ao repositório, artifacts nem logs.

## Como verificar

Workflow: `.github/workflows/hf197-age-real.yml`.

O runner instala `age` do repositório de pacotes do Ubuntu e executa tanto
o teste real quanto a regressão simulada HF196. `age` e `age-keygen` são
obrigatórios; a ausência de uma ferramenta provoca erro do teste.

## Limitações

- **Não** valida o dump completo do PostgreSQL, a cópia dos objetos reais,
  o armazenamento externo, a chave de recuperação da empresa, a restauração
  isolada ou o agendamento do backup.
- Não executa o software do Manager com dados recuperados.
- Não usa credenciais de produção e não habilita HF86.
- A HF196 ainda exige executar fora do GitHub a exportação consistente,
  o armazenamento privado e a assinatura HF191 do manifesto.
- Um runner de CI não é o executor privado adequado para dados reais da empresa.
- A restauração completa continua **não comprovada**. Não declarar segurança
  de desastre apenas porque uma cifra de teste é válida.

Referência: HF196_EMPACOTAMENTO_OFFLINE.md.

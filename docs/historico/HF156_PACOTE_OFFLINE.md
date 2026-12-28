# HF156 — protótipo offline de pacote cifrado (não ativado)

O arquivo `bundle_cifrado_hf156.py` cria um pacote local criptografado AES-256-GCM a partir de **arquivos que já existam localmente** e de um manifesto compatível com HF155, após uma confirmação explícita via parâmetro do chamador. Exige categorias PostgreSQL e Storage, valida hashes SHA-256, evita sobrescrever saídas e recusa saída dentro da pasta de origem.

## Limites rigorosos
- Prova apenas integridade relativa ao manifesto e autenticação do envelope. **Não comprova restauração do banco, completude dos buckets, arquivos 3D ou recuperação do Manager.**
- **Não cria dump, não acessa Supabase, não baixa Storage, não envia arquivo para nuvem, não executa agendamento.** Uso real requer projeto de executor privado separado.
- Limite de **32 MiB de dados**, com processamento em memória: protótipo apenas para amostras fictícias. Não usar com o acervo real sem redesenhar para cifragem em fluxo, recursos limitados e validação de integridade do Storage.
- O arquivo final é cifrado, mas **origens já existentes permanecem no disco local**; usar apenas testes sintéticos neste PR.
- O manifesto precisa ser gerado por executor confiável e autenticado. Hash isolado não prova escopo completo ou autenticidade do produtor.
- Não guardar credenciais, segredos, arquivos cifrados ou arquivos em claro no repositório público ou nos logs CI.
- Nunca considerar o plano Free do Supabase protegido apenas por executar este código. A recuperação real depende de cópia integral do banco e dos bytes do Storage em destino externo privado, política de retenção e restauração isolada validada.

## Próxima etapa prática
Escolher destino externo privado com controle de acesso e retenção, confirmar forma de acesso seguro ao Postgres e Storage, implementar captura em fluxo com criptografia e testar restauração em homologação isolada. HF86 permanece bloqueada para repositório público ou branch não protegida.

## Segurança e custos
Não ativa serviços pagos, não altera visibilidade do repositório, Secrets, branch protection, produção ou backups.

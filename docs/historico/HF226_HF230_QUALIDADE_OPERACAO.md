# HF226 a HF230 — qualidade, produção e confiabilidade

As cinco alterações utilizam o Painel Executivo existente e os dados já carregados pelo Manager.

- **HF226:** mede somente a duração da análise manual de qualidade e produção, em milissegundos, com relógio monotônico. Não declara ganho de velocidade nem mede o aplicativo inteiro.
- **HF227:** divide as duas linhas de cinco métricas do Painel Executivo em grupos de 3+2 para melhor acomodar larguras menores, preservando os mesmos indicadores oficiais. Requer validação visual no aplicativo publicado.
- **HF228:** usa a conferência oficial HF217 e acrescenta contagem agregada de números ausentes, repetidos e registros malformados. Sinais podem se sobrepor; não significam pedidos distintos ou comprovadamente errados.
- **HF229:** apresenta contagem por **tarefa ativa** (não por pedido) de atrasos, entregas previstas, datas ausentes, tarefas prontas e etapas ausentes. Sem mudança de etapa ou agendamento.
- **HF230:** orienta a conferência humana em caso de alertas comerciais ou tarefas atrasadas; ausência de alerta não comprova backups, acesso, disponibilidade nem integridade.

O operador escolhe explicitamente executar a análise no Painel Executivo. A interface não faz novas requisições de rede, não cria backups, campanhas, contatos ou correções automáticas. Não expõe telefones, nomes nem identificadores na síntese.

Os testes automatizados usam dados artificiais e não comprovam a publicação visual no Manager.

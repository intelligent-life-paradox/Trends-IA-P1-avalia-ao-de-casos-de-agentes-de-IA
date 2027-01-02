# P1 Básico — Atendimento universitário

O assistente recebe uma pergunta sobre a Universidade Federal do Ceará (UFC), identifica a intenção, consulta informações institucionais e entrega uma orientação. A prioridade desta etapa é identificar em que parte do atendimento a IA ajuda e em que parte o resultado deve depender de dados oficiais, regras ou de uma decisão do setor responsável.

## Atividades do atendimento

| Atividade | Tipo predominante | Tratamento proposto |
| --- | --- | --- |
| Validar a entrada e montar o histórico recente | Aplicação de regra | Validar o texto e recuperar os turnos da sessão por código. |
| Identificar a intenção da mensagem | Interpretação de linguagem e decisão de encaminhamento | Usar o histórico para classificar a mensagem entre as categorias do manifesto. |
| Validar a categoria devolvida | Aplicação de regra | Conferir por código se o identificador pertence ao conjunto aceito. |
| Localizar procedimentos, contatos e fontes | Consulta a informação | Buscar registros no manifesto ou em páginas institucionais. |
| Redigir a orientação ou pedir esclarecimento | Geração de texto e aplicação de regra | Adaptar a resposta à pergunta e explicitar dúvidas que impeçam uma orientação segura. |
| Conferir a orientação antes de exibi-la | Combinação de interpretação, consulta e aplicação de regra | Comparar as afirmações da resposta com as informações oficiais disponíveis. |
| Decidir sobre um pedido individual de trancamento | Decisão de impacto relevante, consulta e aplicação de regra | Encaminhar a decisão ao fluxo institucional. O chat informa o procedimento. |

## Análise de três funcionalidades

| Pergunta | Classificar a intenção com histórico | Validar a categoria devolvida | Decidir sobre um pedido de trancamento parcial |
| --- | --- | --- | --- |
| **Qual é a entrada?** | Mensagem atual, histórico recente e categorias do manifesto. | Identificador devolvido pelo analista e conjunto de categorias permitidas. | Pedido do estudante, vínculo acadêmico, período letivo, prazo aplicável e regras oficiais vigentes. |
| **Qual resultado é esperado?** | Uma categoria válida. Usar `indefinido` se faltar contexto e `outros` se a intenção estiver fora das categorias. | Resultado válido ou inválido. Quando inválido, informar quais identificadores são aceitos. | Uma decisão institucional fundamentada, registrada pelo fluxo autorizado, com encaminhamento de exceções. |
| **Um LLM é adequado?** | Sim, para triagem. Ele pode relacionar uma pergunta abreviada a turnos anteriores. | Uma comparação determinística com o conjunto do manifesto resolve a tarefa. | Um LLM pode explicar o procedimento publicado. A decisão sobre o pedido exige dados oficiais e autoridade institucional. |
| **Que erros o modelo poderia cometer?** | Trocar categorias próximas, dar peso excessivo a um turno antigo ou presumir a referência de “isso”. | Aceitar um sinônimo ou um rótulo inexistente como válido, ou rejeitar um identificador permitido. | Inventar prazo ou exceção, aplicar uma regra de outro período ou afirmar que o pedido foi aprovado. |
| **Qual seria o impacto?** | Encaminhamento incorreto, uma resposta fora do assunto ou uma pergunta de esclarecimento desnecessária. | Dados inesperados nas próximas etapas, classificação desperdiçada ou interrupção da execução. | O aluno pode perder um prazo ou agir acreditando que sua matrícula já foi alterada. |
| **Existe alternativa mais simples?** | Um menu de categorias ou palavras-chave atende perguntas diretas. Em perguntas como “E como faço isso?”, o menu pode pedir que o aluno escolha o assunto. | Aplicar `strip()` e testar se o valor pertence ao conjunto, como já faz o guardrail em `crew.py`. | Usar o portal institucional e regras determinísticas para condições objetivas, com encaminhamento ao setor competente. |
| **Seria necessária revisão humana?** | Para uso rotineiro, revisar amostras e encaminhar casos que continuem ambíguos após esclarecimento. | A validação de cada saída é automática. A equipe mantém as categorias do manifesto. | O setor autorizado deve avaliar exceções, divergências de dados e decisões que exijam julgamento. |

## Prompt protótipo — classificação da intenção

O protótipo reúne a descrição e o formato de saída de [`avaliar_caso`](src/P1/config/tasks.yaml). O CrewAI preenche os campos com a pergunta atual, o histórico e as categorias do manifesto. O guardrail confere se a saída pertence ao conjunto permitido.

```text
Classifique a intenção principal da mensagem conforme os casos disponíveis.
Use o histórico para interpretar perguntas de acompanhamento.
Se faltar informação para classificar, use "indefinido".
Se a mensagem não se enquadrar nos demais casos, use "outros".

Mensagem: {mensagem}
Histórico recente: {historico}
Casos disponíveis:
{casos}

Formato esperado: apenas o identificador exato do caso, sem explicação,
aspas ou Markdown.
```

## Execução com exemplos fictícios

Os resultados vêm de duas execuções completas já registradas pelo [script de evidências](src/P1/evidencias.py) em 31 de dezembro de 2026 (UTC). O modelo `openai/gpt-6-luna` foi usado nas três etapas, com a mesma configuração em ambas. As colunas de saída registram a categoria produzida pela etapa `avaliar_caso`.

| Caso | Mensagem fictícia | Histórico fornecido | Esperado | Execução 1 | Execução 2 |
| --- | --- | --- | --- | --- | --- |
| Histórico escolar | Onde baixo meu histórico escolar? | Primeiro turno da conversa. | `documentos` | `documentos` | `documentos` |
| Pergunta com contexto | E como faço isso? | Aluno quer trancar uma disciplina. O assistente oferece orientação sobre trancamento parcial. | `matricula` | `matricula` | `matricula` |
| Pergunta sem contexto | E como faço isso? | Primeiro turno da conversa. | `indefinido` | `indefinido` | `indefinido` |

**Resultado:** 3/3 classificações corresponderam ao esperado em cada execução. A mesma mensagem obteve categorias diferentes conforme o histórico. Sem contexto, a categoria representou a incerteza e a resposta final pediu esclarecimento. A repetição com a mesma configuração teve o mesmo resultado nesses casos. A amostra cobre o efeito do histórico, e ainda falta medir o efeito de reformular as instruções, trocar de modelo ou usar entradas mais ambíguas.

O acerto de categoria mede a triagem. A qualidade factual da resposta final exige conferência separada de prazos, procedimentos e fontes. O modelo poderia, por exemplo, citar uma data inexistente mesmo com a categoria correta.

- [Execução 1 — 21:15 UTC](logs/evidencias/p1_basico/atendimento_20261231T211521984993Z.jsonl)
- [Execução 2 — 21:18 UTC](logs/evidencias/p1_basico/atendimento_20261231T211855245205Z.jsonl)

Para reproduzir o experimento completo com as dependências instaladas e `OPENAI_API_KEY` configurada:

```powershell
uv run python -m P1.evidencias --com-resposta --modelo openai/gpt-6-luna
```

## Decisão inicial

Usar o LLM para interpretar mensagens e redigir orientações a partir de fontes oficiais. Aplicar código para validar categorias e regras objetivas. Encaminhar decisões que afetem matrícula, prazos ou direitos do estudante ao fluxo institucional responsável.

# Avaliação de casos de uso de agentes de IA

O chat recebe a pergunta do aluno e passa por três tarefas sequenciais. A Crew classifica a intenção, redige uma resposta com base no manifesto e entrega ao aluno o texto revisado.

## Primeira execução no PowerShell

1. Abra o terminal na pasta que contém o `pyproject.toml`, com Python 3.11 e `uv` instalados.
2. Defina `OPENAI_API_KEY` e `GROQ_API_KEY` no `.env` para os modelos do `agents.yaml`. Para executar os três agentes com um único modelo Groq, defina `GROQ_MODEL` com o prefixo `groq/`.
3. Preencha a seção `informacoes` do manifesto com dados e fontes oficiais. Para habilitar a consulta à página de contatos pelo respondente, defina `UNIVERSIDADE_URL_CONTATOS` no `.env`.
4. Instale as dependências e abra o chat.

   ```powershell
   uv sync --python 3.11
   uv run crewai run
   ```

## Testes do Nível Básico pela CLI

A [entrega do P1 Básico](P1-Basico.md) reúne a análise das funcionalidades,
o prompt protótipo e os resultados dos testes.

Com as dependências instaladas e a credencial do modelo configurada no
`.env`, execute na raiz do projeto:

```powershell
uv run python -m P1.evidencias --saida logs/evidencias/p1_basico
```

O comando executa o prompt `avaliar_caso` com três mensagens fictícias.
Cada execução cria um arquivo `classificacao_*.jsonl`, com uma linha por
caso contendo o modelo, a entrada, a categoria esperada e a saída observada.
O código de saída é 1 se houver divergência ou falha durante um caso.

Para inspecionar a execução mais recente no PowerShell:

```powershell
$log = Get-ChildItem logs/evidencias/p1_basico/classificacao_*.jsonl |
    Sort-Object Name -Descending | Select-Object -First 1
Get-Content -Encoding UTF8 -LiteralPath $log.FullName |
    ForEach-Object { $_ | ConvertFrom-Json } |
    Format-Table caso, esperado, observado, passou, erro
```

Para executar também o respondente e o revisor, use:

```powershell
uv run python -m P1.evidencias --com-resposta
```

Nesse modo o terminal exibe a mensagem final ao aluno. Ela também fica no
campo `resposta_final` dos arquivos `atendimento_*.jsonl`, no mesmo diretório.
O campo `passou` indica que o caso terminou e que a categoria retornada pelo
analista bate com a esperada. Em caso de falha, consulte `erro` e, quando
disponível, `codigo_erro`.

Se tiver apenas a credencial da OpenAI, escolha o mesmo modelo para as três etapas:

```powershell
uv run python -m P1.evidencias --com-resposta --modelo openai/gpt-6-luna
```

## Onde editar

- `src/P1/config/manifesto_universidade.yaml` contém as categorias e as informações oficiais.
- `src/P1/config/agents.yaml` contém os papéis, objetivos e modelos dos agentes.
- `src/P1/config/tasks.yaml` contém os prompts e as dependências entre as tarefas.
- `src/P1/crew.py` monta a Crew e recebe os turnos do chat.
- `src/P1/main.py` carrega o `.env` e abre a conversa.

import logging
import os
from pathlib import Path

import yaml
from crewai import LLM, Agent, Crew, Flow, Process, Task, TaskOutput
from crewai.flow import ConversationConfig, ConversationState, listen
from crewai.project import CrewBase, agent, crew, task
from crewai_tools import ScrapeWebsiteTool
from pydantic import ValidationError

from P1.schemas import EntradaCrew, InputData, ManifestoUniversidade

logger = logging.getLogger(__name__)


def carregar_manifesto() -> ManifestoUniversidade:
    caminho = Path(__file__).parent / "config" / "manifesto_universidade.yaml"
    dados = yaml.safe_load(caminho.read_text(encoding="utf-8"))
    return ManifestoUniversidade.model_validate(dados)


@CrewBase
class P1:
    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    def __init__(self, manifesto: ManifestoUniversidade | None = None) -> None:
        self.manifesto = manifesto if manifesto is not None else carregar_manifesto()

    @agent
    def analista(self) -> Agent:
        config = self.agents_config["analista"]
        model = os.getenv("P1_MODEL") or os.getenv("GROQ_MODEL") or config["llm"]
        effort = "low" if model.startswith("groq/") else "none"
        return Agent(
            config=config,
            llm=LLM(model=model, temperature=0, reasoning_effort=effort),
        )

    @agent
    def respondente(self) -> Agent:
        config = self.agents_config["respondente"]
        model = os.getenv("P1_MODEL") or os.getenv("GROQ_MODEL") or config["llm"]
        url_contatos = os.getenv("UNIVERSIDADE_URL_CONTATOS", "").strip()
        tools = [ScrapeWebsiteTool(website_url=url_contatos)] if url_contatos else []
        return Agent(
            config=config,
            llm=LLM(
                model=model,
                temperature=None if model.startswith("openai/") else 0.5,
                reasoning_effort="medium",
            ),
            tools=tools,
        )

    @agent
    def revisor(self) -> Agent:
        config = self.agents_config["revisor"]
        model = os.getenv("P1_MODEL") or os.getenv("GROQ_MODEL") or config["llm"]
        return Agent(
            config=config,
            llm=LLM(
                model=model,
                temperature=None if model.startswith("openai/") else 0.1,
                reasoning_effort="high",
            ),
        )

    def validar_categoria(self, resultado: TaskOutput) -> tuple[bool, str]:
        categoria = resultado.raw.strip()
        if categoria in self.manifesto.casos:
            return True, categoria

        opcoes = ", ".join(self.manifesto.casos)
        return False, f"Retorne apenas um identificador válido: {opcoes}."

    @task
    def avaliar_caso(self) -> Task:
        return Task(
            config=self.tasks_config["avaliar_caso"],
            guardrail=self.validar_categoria,
            guardrail_max_retries=2,
        )

    @task
    def redigir_mensagem(self) -> Task:
        return Task(config=self.tasks_config["redigir_mensagem"])

    @task
    def revisar_resposta(self) -> Task:
        return Task(config=self.tasks_config["revisar_resposta"])

    @crew
    def crew(self) -> Crew:
        return Crew(agents=self.agents, tasks=self.tasks, process=Process.sequential)


@ConversationConfig(trace_scope="turn")
class AtendimentoUniversitario(Flow[ConversationState]):
    def route_turn(self, context: dict) -> str:
        return "triagem"

    @listen("triagem")
    async def atender(self) -> str:
        try:
            pedido = InputData(mensagem=self.state.current_user_message or "")
        except ValidationError:
            return "Qual é a sua dúvida sobre a universidade?"

        try:
            manifesto = carregar_manifesto()
        except (OSError, yaml.YAMLError, ValidationError):
            logger.exception("Não foi possível carregar o manifesto da universidade.")
            return "Não consegui consultar as informações da universidade neste momento."

        dados = manifesto.model_dump(mode="json")
        historico = "\n".join(
            f"{mensagem.role}: {mensagem.content}"
            for mensagem in self.state.messages[-7:-1]
            if mensagem.role in {"user", "assistant"} and mensagem.content
        )
        entrada = EntradaCrew(
            mensagem=pedido.mensagem,
            casos=yaml.safe_dump(dados["casos"], allow_unicode=True, sort_keys=False),
            manifesto_universidade=yaml.safe_dump(
                dados["informacoes"], allow_unicode=True, sort_keys=False
            ),
            historico=historico or "Primeiro turno da conversa.",
        )

        resultado = await P1(manifesto).crew().kickoff_async(inputs=entrada.model_dump())
        return resultado.raw

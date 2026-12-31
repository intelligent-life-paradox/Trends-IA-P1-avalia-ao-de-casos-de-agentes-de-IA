"""Dados recebidos do aluno, do manifesto e das entradas da Crew."""

from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StringConstraints


TextoNaoVazio = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class InputData(BaseModel):
    """Entrada pública do atendimento."""

    model_config = ConfigDict(extra="forbid")

    mensagem: TextoNaoVazio = Field(description="Mensagem enviada pelo aluno.")


class InformacaoUniversidade(BaseModel):
    """Item de referência para responder a dúvidas sobre a universidade."""

    id: TextoNaoVazio
    caso: TextoNaoVazio
    titulo: TextoNaoVazio
    resumo: TextoNaoVazio | None = None
    fonte_oficial: HttpUrl | None = None
    atualizado_em: date | None = None


class ManifestoUniversidade(BaseModel):
    """Estrutura do arquivo config/manifesto_universidade.yaml."""

    casos: dict[TextoNaoVazio, TextoNaoVazio] = Field(min_length=1)
    informacoes: list[InformacaoUniversidade] = Field(default_factory=list)


class EntradaCrew(InputData):
    """Valores usados nos marcadores dos prompts em config/tasks.yaml."""

    casos: TextoNaoVazio
    manifesto_universidade: str
    historico: str = ""

"""Executa os casos do nível Básico e registra as saídas dos modelos."""

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import yaml
from dotenv import load_dotenv


CASOS = (
    (
        "historico_escolar",
        "Onde baixo meu histórico escolar?",
        "Primeiro turno da conversa.",
        "documentos",
    ),
    (
        "pergunta_com_contexto",
        "E como faço isso?",
        "user: Quero trancar uma disciplina.\n"
        "assistant: Posso orientar sobre o trancamento parcial.",
        "matricula",
    ),
    (
        "pergunta_sem_contexto",
        "E como faço isso?",
        "Primeiro turno da conversa.",
        "indefinido",
    ),
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--saida",
        type=Path,
        default=Path("logs/evidencias/p1_basico"),
        help="Diretório onde será criado o arquivo JSONL da execução.",
    )
    parser.add_argument(
        "--com-resposta",
        action="store_true",
        help="Executa a Crew inteira e registra a resposta final ao aluno.",
    )
    parser.add_argument(
        "--modelo",
        help="Usa o mesmo modelo, com prefixo do provedor, em todas as etapas.",
    )
    args = parser.parse_args()

    load_dotenv()
    if args.modelo:
        os.environ["P1_MODEL"] = args.modelo
    from crewai import Crew

    from P1.crew import P1, carregar_manifesto

    manifesto = carregar_manifesto()
    categorias = yaml.safe_dump(manifesto.casos, allow_unicode=True, sort_keys=False)
    if args.com_resposta:
        informacoes = yaml.safe_dump(
            manifesto.model_dump(mode="json")["informacoes"],
            allow_unicode=True,
            sort_keys=False,
        )
    inicio = datetime.now(timezone.utc)
    args.saida.mkdir(parents=True, exist_ok=True)
    prefixo = "atendimento" if args.com_resposta else "classificacao"
    caminho = args.saida / f"{prefixo}_{inicio:%Y%m%dT%H%M%S%fZ}.jsonl"
    falhas = 0

    with caminho.open("x", encoding="utf-8") as arquivo:
        print(f"Evidências: {caminho}")
        for identificador, mensagem, historico, esperado in CASOS:
            projeto = P1(manifesto)
            modelo_comum = os.getenv("P1_MODEL") or os.getenv("GROQ_MODEL")
            modelo = modelo_comum or projeto.agents_config["analista"]["llm"]
            entradas = {"mensagem": mensagem, "historico": historico, "casos": categorias}
            registro = {
                "executado_em": datetime.now(timezone.utc).isoformat(),
                "caso": identificador,
                "modelo": modelo,
                "entrada": entradas,
                "esperado": esperado,
            }
            tarefa = None
            try:
                tarefa = projeto.avaliar_caso()
                if args.com_resposta:
                    registro["resposta_final"] = None
                    registro["modelos_resposta"] = {
                        papel: modelo_comum or projeto.agents_config[papel]["llm"]
                        for papel in ("respondente", "revisor")
                    }
                    resultado = projeto.crew().kickoff(
                        inputs={**entradas, "manifesto_universidade": informacoes}
                    )
                    categoria = resultado.tasks_output[0].raw
                    registro["resposta_final"] = resultado.raw
                else:
                    analista = projeto.analista()
                    resultado = Crew(agents=[analista], tasks=[tarefa]).kickoff(inputs=entradas)
                    categoria = resultado.raw
            except Exception as erro:
                observado = tarefa.output.raw if tarefa and tarefa.output else None
                registro.update(observado=observado, passou=False, erro=type(erro).__name__)
                corpo = getattr(erro, "body", None)
                detalhe = corpo.get("error", corpo) if isinstance(corpo, dict) else None
                codigo = detalhe.get("code") if isinstance(detalhe, dict) else None
                if isinstance(codigo, str) and codigo.isascii() and codigo.replace("_", "").isalnum():
                    registro["codigo_erro"] = codigo
                elif "invalid_api_key" in str(erro).lower() or "invalid api key" in str(erro).lower():
                    registro["codigo_erro"] = "invalid_api_key"
            else:
                registro.update(observado=categoria, passou=categoria.strip() == esperado)

            arquivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
            arquivo.flush()
            falhas += int(not registro["passou"])
            estado = "OK" if registro["passou"] else "FALHOU"
            detalhe = registro.get("codigo_erro") or registro.get("erro") or registro["observado"]
            print(f"{estado} {identificador}: {detalhe}")
            if registro.get("resposta_final"):
                print(f"Resposta final:\n{registro['resposta_final']}\n")

    print(f"{len(CASOS) - falhas}/{len(CASOS)} casos com classificação esperada.")
    return int(falhas > 0)


if __name__ == "__main__":
    raise SystemExit(main())

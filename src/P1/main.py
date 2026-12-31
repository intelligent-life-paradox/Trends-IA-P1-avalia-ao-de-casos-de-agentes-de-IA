from dotenv import load_dotenv


def run() -> None:
    load_dotenv()
    from P1.crew import AtendimentoUniversitario

    AtendimentoUniversitario().chat()


if __name__ == "__main__":
    run()

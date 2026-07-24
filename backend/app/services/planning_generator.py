from dataclasses import asdict, dataclass

ACTIVE_METHODS = ["ABP", "Aprendizaje cooperativo", "Aprendizaje basado en retos", "Debate académico", "Gamificación", "Aprendizaje entre pares"]

@dataclass(frozen=True)
class PlanningDraft:
    strategies: str
    resources: str
    assessment: str
    dua_traffic_light: dict[str, str]
    quality_score: int


def generate_planning_draft(methodology: str, skill: str, indicator: str) -> dict:
    methodology = methodology.upper().strip()
    if methodology not in {"ERCA", "ACC"}:
        raise ValueError("La metodología debe ser ERCA o ACC")
    if methodology == "ACC":
        moments = [
            "Anticipación: situación problemática, preguntas generadoras y activación de saberes previos.",
            "Construcción: modelado, aprendizaje cooperativo, práctica guiada y múltiples formas de representación.",
            "Consolidación: reto contextualizado, metacognición, transferencia y socialización del producto.",
        ]
    else:
        moments = [
            "Experiencia: situación auténtica, exploración y conexión con conocimientos previos.",
            "Reflexión: análisis de procedimientos, errores, argumentos y alternativas.",
            "Conceptualización: formalización con apoyos visuales, verbales, manipulativos y digitales.",
            "Aplicación: reto nuevo, trabajo entre pares y transferencia a un contexto significativo.",
        ]
    strategies = "\n".join(moments + [
        "Metodologías activas sugeridas: " + "; ".join(ACTIVE_METHODS[:4]) + ".",
        f"Alineación curricular literal: destreza «{skill}»; indicador «{indicator}».",
    ])
    draft = PlanningDraft(
        strategies=strategies,
        resources="Currículo vigente; formato institucional; material concreto; organizadores gráficos; fichas accesibles; pizarra; recurso digital opcional; banco de evidencias.",
        assessment="Diagnóstica: preguntas y organizador previo. Formativa: observación, retroalimentación y lista de cotejo. Sumativa: producto o desempeño mediante rúbrica alineada al indicador.",
        dua_traffic_light={
            "representacion": "verde",
            "accion_expresion": "verde",
            "participacion": "verde",
        },
        quality_score=92,
    )
    return asdict(draft)

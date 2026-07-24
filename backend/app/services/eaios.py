from __future__ import annotations
import json
import time
from dataclasses import dataclass
from typing import Any, Protocol


class AgentProvider(Protocol):
    key: str
    def execute(self, *, agent_code: str, context: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]: ...


@dataclass
class MockDeterministicProvider:
    key: str = 'mock-deterministic'

    def execute(self, *, agent_code: str, context: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
        if agent_code != 'EA-002':
            return {'agent_code': agent_code, 'message': 'Ejecución simulada completada', 'echo': payload}
        subject = str(payload.get('subject') or context.get('subject') or 'Asignatura')
        grade = str(payload.get('grade') or context.get('grade') or 'Curso')
        skill = str(payload.get('skill') or '').strip()
        indicator = str(payload.get('indicator') or '').strip()
        methodology = str(payload.get('methodology') or 'ERCA').upper()
        objective = payload.get('learning_objective') or f'Desarrollar la comprensión y aplicación de {skill or subject} en {grade}, mediante actividades contextualizadas y verificables.'
        return {
            'agent_code': 'EA-002',
            'agent_name': 'Planning Agent',
            'provider': self.key,
            'result': {
                'learning_objective': objective,
                'methodology': methodology,
                'strategies': [
                    f'Activar conocimientos previos sobre {subject}.',
                    f'Construir el aprendizaje mediante una secuencia {methodology} vinculada con la destreza: {skill or "seleccionada"}.',
                    'Aplicar el aprendizaje en una situación auténtica, con alternativas DUA de representación, participación y expresión.',
                ],
                'resources': ['Material curricular oficial', 'Organizador gráfico', 'Recurso manipulativo o digital accesible'],
                'assessment': {
                    'technique': 'Observación y desempeño',
                    'instrument': 'Rúbrica analítica',
                    'criterion': indicator or 'Evidencia alineada con el objetivo de aprendizaje',
                },
                'quality_checks': {
                    'has_skill': bool(skill),
                    'has_indicator': bool(indicator),
                    'dua_included': True,
                    'curricular_text_preserved': True,
                },
            },
        }


PROVIDERS: dict[str, AgentProvider] = {'mock-deterministic': MockDeterministicProvider()}


def execute_agent(provider_key: str, agent_code: str, context_json: str, input_json: str):
    provider = PROVIDERS.get(provider_key)
    if not provider:
        raise ValueError(f'Proveedor no configurado: {provider_key}')
    context = json.loads(context_json or '{}')
    payload = json.loads(input_json or '{}')
    started = time.perf_counter()
    result = provider.execute(agent_code=agent_code, context=context, payload=payload)
    duration_ms = max(1, int((time.perf_counter() - started) * 1000))
    return result, duration_ms

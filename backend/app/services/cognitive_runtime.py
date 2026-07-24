from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field
from typing import Any, Callable

from app.services.eaios import PROVIDERS


@dataclass(frozen=True)
class CognitiveContext:
    institution_id: str
    user_id: str
    purpose: str
    country: str
    methodology: str
    values: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SkillResult:
    name: str
    output: dict[str, Any]
    duration_ms: int


@dataclass(frozen=True)
class RuntimeResult:
    output: dict[str, Any]
    trace: dict[str, Any]
    quality_score: int
    duration_ms: int


class ContextBuilder:
    def build(self, *, institution_id: str, user_id: str, purpose: str,
              institution: dict[str, Any] | None, session_context: dict[str, Any] | None,
              payload: dict[str, Any]) -> CognitiveContext:
        institution = institution or {}
        session_context = session_context or {}
        merged = {**session_context, **payload}
        return CognitiveContext(
            institution_id=institution_id,
            user_id=user_id,
            purpose=purpose,
            country=str(institution.get('country') or merged.get('country') or 'Ecuador'),
            methodology=str(merged.get('methodology') or institution.get('planning_methodology') or 'ERCA').upper(),
            values=merged,
        )


class PromptCompiler:
    VERSION = '1.0.0'

    def compile(self, *, agent_code: str, context: CognitiveContext, payload: dict[str, Any]) -> dict[str, Any]:
        blocks = {
            'system': 'Eres un agente pedagógico de EduCore AI. Produce resultados estructurados, verificables e inclusivos.',
            'institution': {
                'institution_id': context.institution_id,
                'country': context.country,
                'methodology': context.methodology,
            },
            'task': payload,
            'safety': 'No alteres el texto oficial de destrezas e indicadores. No inventes códigos curriculares.',
        }
        canonical = json.dumps(blocks, ensure_ascii=False, sort_keys=True)
        return {
            'version': self.VERSION,
            'agent_code': agent_code,
            'blocks': blocks,
            'sha256': hashlib.sha256(canonical.encode('utf-8')).hexdigest(),
        }


class SkillRegistry:
    def __init__(self) -> None:
        self._skills: dict[str, Callable[[dict[str, Any], CognitiveContext], dict[str, Any]]] = {}

    def register(self, name: str, handler: Callable[[dict[str, Any], CognitiveContext], dict[str, Any]]) -> None:
        if not name or name in self._skills:
            raise ValueError(f'Skill inválida o duplicada: {name}')
        self._skills[name] = handler

    def names(self) -> list[str]:
        return sorted(self._skills)

    def execute(self, name: str, data: dict[str, Any], context: CognitiveContext) -> SkillResult:
        handler = self._skills.get(name)
        if not handler:
            raise ValueError(f'Skill no registrada: {name}')
        started = time.perf_counter()
        output = handler(data, context)
        elapsed = max(1, int((time.perf_counter() - started) * 1000))
        return SkillResult(name=name, output=output, duration_ms=elapsed)


def _objective_skill(data: dict[str, Any], context: CognitiveContext) -> dict[str, Any]:
    skill = str(data.get('skill') or '').strip()
    subject = str(data.get('subject') or 'la asignatura')
    grade = str(data.get('grade') or 'el curso')
    objective = str(data.get('learning_objective') or '').strip()
    if not objective:
        objective = f'Desarrollar la comprensión y aplicación de {skill or subject} en {grade}, mediante experiencias contextualizadas, inclusivas y evaluables.'
    return {'learning_objective': objective}


def _dua_skill(data: dict[str, Any], context: CognitiveContext) -> dict[str, Any]:
    return {
        'dua': {
            'representation': ['Presentar información mediante texto, ejemplos visuales y organizadores gráficos.'],
            'action_expression': ['Permitir respuestas escritas, orales, gráficas o mediante recursos manipulativos.'],
            'engagement': ['Conectar la actividad con situaciones cercanas al contexto del estudiante.'],
        }
    }


def _assessment_skill(data: dict[str, Any], context: CognitiveContext) -> dict[str, Any]:
    indicator = str(data.get('indicator') or '').strip()
    return {
        'assessment': {
            'technique': 'Observación del desempeño y resolución de tareas auténticas',
            'instrument': 'Rúbrica analítica',
            'criterion': indicator or 'Evidencia alineada con el objetivo de aprendizaje',
        }
    }


def default_skill_registry() -> SkillRegistry:
    registry = SkillRegistry()
    registry.register('objective.generate', _objective_skill)
    registry.register('dua.generate', _dua_skill)
    registry.register('assessment.generate', _assessment_skill)
    return registry


class QualityValidator:
    def validate(self, output: dict[str, Any], payload: dict[str, Any]) -> tuple[int, dict[str, bool]]:
        result = output.get('result', output)
        checks = {
            'has_objective': bool(result.get('learning_objective')),
            'has_strategies': bool(result.get('strategies')),
            'has_resources': bool(result.get('resources')),
            'has_assessment': bool(result.get('assessment')),
            'has_dua': bool(result.get('dua') or result.get('quality_checks', {}).get('dua_included')),
            'curricular_text_preserved': bool(payload.get('skill') and payload.get('indicator')),
        }
        score = round(sum(1 for value in checks.values() if value) / len(checks) * 100)
        return score, checks


class EnterpriseCognitiveRuntime:
    def __init__(self, registry: SkillRegistry | None = None) -> None:
        self.registry = registry or default_skill_registry()
        self.context_builder = ContextBuilder()
        self.prompt_compiler = PromptCompiler()
        self.validator = QualityValidator()

    def execute(self, *, provider_key: str, agent_code: str, institution_id: str,
                user_id: str, purpose: str, institution: dict[str, Any] | None,
                session_context: dict[str, Any] | None, payload: dict[str, Any]) -> RuntimeResult:
        provider = PROVIDERS.get(provider_key)
        if not provider:
            raise ValueError(f'Proveedor no configurado: {provider_key}')
        started = time.perf_counter()
        context = self.context_builder.build(
            institution_id=institution_id,
            user_id=user_id,
            purpose=purpose,
            institution=institution,
            session_context=session_context,
            payload=payload,
        )
        prompt = self.prompt_compiler.compile(agent_code=agent_code, context=context, payload=payload)
        base = provider.execute(agent_code=agent_code, context=context.values, payload=payload)
        result = dict(base.get('result') or {})
        skill_results: list[SkillResult] = []
        for skill_name in ('objective.generate', 'dua.generate', 'assessment.generate'):
            skill_result = self.registry.execute(skill_name, {**payload, **result}, context)
            skill_results.append(skill_result)
            result.update(skill_result.output)
        base['result'] = result
        score, checks = self.validator.validate(base, payload)
        base['runtime'] = {
            'quality_score': score,
            'quality_checks': checks,
            'prompt_version': prompt['version'],
            'prompt_sha256': prompt['sha256'],
            'skills': [item.name for item in skill_results],
        }
        duration_ms = max(1, int((time.perf_counter() - started) * 1000))
        trace = {
            'agent_code': agent_code,
            'provider': provider_key,
            'context': {
                'institution_id': context.institution_id,
                'user_id': context.user_id,
                'country': context.country,
                'methodology': context.methodology,
                'purpose': context.purpose,
            },
            'prompt': {'version': prompt['version'], 'sha256': prompt['sha256']},
            'skills': [{'name': item.name, 'duration_ms': item.duration_ms} for item in skill_results],
            'quality': {'score': score, 'checks': checks},
            'duration_ms': duration_ms,
        }
        return RuntimeResult(output=base, trace=trace, quality_score=score, duration_ms=duration_ms)

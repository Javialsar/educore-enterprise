from app.services.cognitive_runtime import EnterpriseCognitiveRuntime, ContextBuilder, PromptCompiler, default_skill_registry


def sample_payload():
    return {
        'subject': 'Matemática',
        'grade': 'Noveno EGB',
        'skill': 'M.4.1.1 Resolver problemas con números reales',
        'indicator': 'I.M.4.1.1',
        'methodology': 'ERCA',
    }


def test_context_builder_merges_session_and_payload_with_payload_priority():
    context = ContextBuilder().build(
        institution_id='inst-1', user_id='user-1', purpose='planning',
        institution={'country': 'Ecuador', 'planning_methodology': 'ACC'},
        session_context={'grade': 'Octavo EGB', 'methodology': 'ABP'},
        payload={'grade': 'Noveno EGB'},
    )
    assert context.values['grade'] == 'Noveno EGB'
    assert context.methodology == 'ABP'
    assert context.country == 'Ecuador'


def test_prompt_compiler_is_deterministic_and_versioned():
    builder = ContextBuilder()
    context = builder.build(institution_id='i', user_id='u', purpose='planning', institution={}, session_context={}, payload=sample_payload())
    compiler = PromptCompiler()
    first = compiler.compile(agent_code='EA-002', context=context, payload=sample_payload())
    second = compiler.compile(agent_code='EA-002', context=context, payload=sample_payload())
    assert first['sha256'] == second['sha256']
    assert first['version'] == '1.0.0'


def test_default_skills_are_registered():
    names = default_skill_registry().names()
    assert names == ['assessment.generate', 'dua.generate', 'objective.generate']


def test_runtime_executes_planning_agent_with_quality_and_trace():
    result = EnterpriseCognitiveRuntime().execute(
        provider_key='mock-deterministic', agent_code='EA-002',
        institution_id='inst-1', user_id='user-1', purpose='planning',
        institution={'country': 'Ecuador', 'planning_methodology': 'ERCA'},
        session_context={}, payload=sample_payload(),
    )
    assert result.quality_score == 100
    assert result.output['result']['assessment']['criterion'] == 'I.M.4.1.1'
    assert result.output['result']['dua']['representation']
    assert result.output['runtime']['skills'] == ['objective.generate', 'dua.generate', 'assessment.generate']
    assert result.trace['context']['institution_id'] == 'inst-1'
    assert result.duration_ms >= 1

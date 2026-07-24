import json
from app.services.eaios import execute_agent


def test_mock_planning_agent_is_deterministic_and_preserves_curriculum():
    payload=json.dumps({'subject':'Matemática','grade':'Noveno EGB','skill':'M.4.1.1 Resolver problemas','indicator':'I.M.4.1.1','methodology':'ERCA'},ensure_ascii=False)
    out,duration=execute_agent('mock-deterministic','EA-002','{}',payload)
    assert out['result']['methodology']=='ERCA'
    assert out['result']['assessment']['criterion']=='I.M.4.1.1'
    assert out['result']['quality_checks']['curricular_text_preserved'] is True
    assert duration >= 1


def test_unknown_provider_is_rejected():
    try:
        execute_agent('missing','EA-002','{}','{}')
        assert False
    except ValueError as exc:
        assert 'Proveedor no configurado' in str(exc)

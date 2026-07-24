import pytest
from app.services.planning_generator import generate_planning_draft

@pytest.mark.parametrize("methodology,moments", [("ERCA", ["Experiencia", "Reflexión", "Conceptualización", "Aplicación"]), ("ACC", ["Anticipación", "Construcción", "Consolidación"])])
def test_draft(methodology, moments):
    result = generate_planning_draft(methodology, "DCD literal", "Indicador literal")
    for moment in moments:
        assert moment in result["strategies"]
    assert result["quality_score"] >= 90
    assert set(result["dua_traffic_light"].values()) == {"verde"}

def test_invalid_methodology():
    with pytest.raises(ValueError):
        generate_planning_draft("OTRA", "x", "y")

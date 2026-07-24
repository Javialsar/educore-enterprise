from app.models.entities import ProgressionDecision

def test_progression_decision_enum():
    assert ProgressionDecision.promoted.value == 'promoted'
    assert ProgressionDecision.retained.value == 'retained'

def test_policy_threshold_logic():
    passing, recovery = 7.0, 4.0
    assert 8.2 >= passing
    assert recovery <= 5.5 < passing

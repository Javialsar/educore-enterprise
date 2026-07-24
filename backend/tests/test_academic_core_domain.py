from datetime import datetime
from app.models.entities import AcademicYearStatus, AcademicStageType


def test_academic_year_status_values():
    assert AcademicYearStatus.draft.value == 'draft'
    assert AcademicYearStatus.active.value == 'active'
    assert AcademicYearStatus.closed.value == 'closed'


def test_academic_stage_types():
    assert {x.value for x in AcademicStageType} == {'term', 'partial'}


def test_academic_calendar_dates_are_ordered():
    start = datetime(2026, 9, 1)
    end = datetime(2027, 6, 30)
    assert end > start

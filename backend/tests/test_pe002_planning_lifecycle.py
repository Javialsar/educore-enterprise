import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.models.entities import Institution, Planning, PlanningStatus, Teacher, User, UserRole
from app.services.planning_lifecycle import (
    LifecycleError,
    LifecyclePermissionError,
    assert_can_edit,
    available_actions,
    transition,
)


def session():
    engine = create_engine('sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    return Session(engine)


def seed(db: Session):
    institution = Institution(name='UE Prueba')
    db.add(institution); db.flush()
    owner = User(institution_id=institution.id, full_name='Docente', email='docente@test.ec', password_hash='x', role=UserRole.teacher)
    manager = User(institution_id=institution.id, full_name='Rector', email='rector@test.ec', password_hash='x', role=UserRole.rector)
    outsider = User(institution_id=institution.id, full_name='Otro', email='otro@test.ec', password_hash='x', role=UserRole.teacher)
    teacher = Teacher(institution_id=institution.id, full_name='Docente', email='teacher@test.ec')
    db.add_all([owner, manager, outsider, teacher]); db.flush()
    planning = Planning(
        teacher_id=teacher.id, created_by_user_id=owner.id, title='Unidad 1', subject='Matemática', grade='Noveno',
        skill='Destreza curricular oficial suficientemente completa', indicator='Indicador oficial de evaluación completo',
        learning_objective='Resolver problemas aplicando estrategias pertinentes para situaciones reales.', methodology='ERCA',
        strategies='Experiencia, reflexión, conceptualización y aplicación mediante trabajo cooperativo.',
        resources='Material concreto, guía visual accesible y calculadora.',
        assessment='Observación mediante rúbrica, evidencia de resolución y criterio de logro.',
        dua_representation='verde', dua_action_expression='verde', dua_engagement='verde',
    )
    db.add(planning); db.commit(); db.refresh(planning)
    return planning, owner, manager, outsider


def test_only_draft_is_editable_by_owner_or_manager():
    db=session(); planning, owner, manager, outsider=seed(db)
    assert_can_edit(planning, owner)
    assert_can_edit(planning, manager)
    with pytest.raises(LifecyclePermissionError): assert_can_edit(planning, outsider)
    planning.status=PlanningStatus.review
    with pytest.raises(LifecycleError): assert_can_edit(planning, owner)


def test_submit_validates_locks_and_versions():
    db=session(); planning, owner, _, _=seed(db)
    row=transition(db, planning, owner, 'submit', 'Listo para revisión')
    db.commit()
    assert planning.status == PlanningStatus.review
    assert planning.locked_at is not None
    assert planning.submitted_at is not None
    assert planning.lifecycle_version == 1
    assert row.action_code == 'submit'
    assert row.lifecycle_version == 1


def test_manager_returns_for_changes_with_required_comment():
    db=session(); planning, owner, manager, _=seed(db)
    transition(db, planning, owner, 'submit'); db.commit()
    with pytest.raises(LifecycleError): transition(db, planning, manager, 'return', '')
    transition(db, planning, manager, 'return', 'Corregir la evaluación'); db.commit()
    assert planning.status == PlanningStatus.draft
    assert planning.locked_at is None
    assert planning.lifecycle_version == 2


def test_available_actions_respect_role_and_status():
    db=session(); planning, owner, manager, outsider=seed(db)
    assert {a.code for a in available_actions(planning, owner)} == {'submit','archive'}
    assert {a.code for a in available_actions(planning, outsider)} == set()
    transition(db, planning, owner, 'submit'); db.commit()
    assert {a.code for a in available_actions(planning, manager)} == {'return','approve','archive'}
    assert {a.code for a in available_actions(planning, owner)} == set()

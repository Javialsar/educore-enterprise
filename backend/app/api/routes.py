from io import BytesIO, StringIO
import csv
import json
import hashlib
import secrets
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import distinct, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import create_access_token, hash_password, verify_password
from app.models.entities import (
    CurriculumImportBatch, CurriculumItem, CurriculumRelation, Institution, Planning,
    PlanningStatus, PlanningTemplate, PlanningTransition, PlanningVersion, PlanningComment, EvaluationInstrument, InstitutionalPlanningTemplate, Teacher, User, UserRole,
    AcademicPeriod, AcademicPeriodStatus, CourseGroup, Student, Enrollment, EnrollmentStatus,
    AttendanceSession, AttendanceRecord, AttendanceStatus, GradeCategory, GradeEntry,
    AcademicYear, AcademicYearStatus, AcademicStage, AcademicStageType, AcademicWeek,
    AcademicCalendarEvent, AcademicDomainEvent, Campus, AcademicShift, EducationLevel, GradeDefinition, LearningSpace, ClassSection, StructureStatus,
    InstitutionalSubject, WorkloadPolicy, TeacherAssignment, TeacherDuty, WorkloadType, AssignmentStatus,
    TimeBlock, TeacherAvailability, AvailabilityType, ScheduleVersion, ScheduleStatus, ScheduledLesson,
    SectionEnrollment, ClassAttendanceSession, ClassAttendanceRecord, AttendanceJustification, AttendanceAlert,
    AttendanceSessionStatus, JustificationStatus, AlertSeverity,
    GradebookCategory, AssessmentActivity, AssessmentScore, PerformanceAlert, AssessmentStatus,
    ProgressionPolicy, AcademicProgressionRecord, AcademicHistoryEntry, ProgressionDecision, ProgressionStatus,
    PlanningReviewRound, PlanningWorkflowObservation, PlanningWorkflowApproval, WorkflowRoundStatus, WorkflowObservationStatus, WorkflowPriority, WorkflowApprovalStatus,
    AgentDefinition, AIToolDefinition, AISession, AIExecution, AgentStatus, AISessionStatus, AIExecutionStatus,
    Organization, OrganizationStatus, InstitutionStatus, InstitutionContact, UserSession, UserSessionStatus, PasswordResetToken, ConfigurationEntry, KernelAuditEntry, UserInvitation, UserCampusAssignment, PlanningWorkspace, PlanningRecommendation, PlanningRecommendationStatus, PlanningTimelineEvent, PlanningValidationRun, PlanningDomainEvent,
)
from app.schemas.common import *
from app.services.curriculum_import import parse_curriculum_file, parse_teacher_file
from app.services.document_export import planning_to_docx
from app.services.pdf_export import planning_to_pdf
from app.services.planning_generator import generate_planning_draft
from app.services.planning_editor import planning_snapshot, evaluate_planning_quality
from app.services.planning_studio import get_or_create_workspace, add_timeline, autosave as studio_autosave, generate_recommendations
from app.services.planning_engine import validate_planning, persist_validation, replace_recommendations, emit_event
from app.services.planning_lifecycle import (
    LifecycleError, LifecyclePermissionError, assert_can_edit, available_actions, transition as lifecycle_transition,
)
from app.services.institutional_templates import discover_placeholders, render_institutional_docx, validate_docx
from app.services.scheduling import generate_schedule
from app.services.attendance_engine import student_summary, attendance_xlsx, attendance_pdf
from app.services.gradebook import student_grade_summary, gradebook_xlsx, gradebook_pdf
from app.services.progression import calculate_progression, progression_xlsx, progression_pdf
from app.services.workflow_engine import OPEN_OBSERVATION_STATUSES, round_is_overdue, workflow_ready_for_publication, can_complete_round
from app.services.eaios import execute_agent, PROVIDERS
from app.services.cognitive_runtime import EnterpriseCognitiveRuntime, default_skill_registry
from app.services.kernel import audit, REDACTED
from app.services.authentication import create_session, rotate_refresh, revoke_session, issue_reset, consume_reset
from app.core.permissions import Permission, require_permission

router = APIRouter(prefix='/api/v1')
MANAGER_ROLES = {UserRole.admin, UserRole.rector, UserRole.coordinator}
ALLOWED_TRANSITIONS = {
    PlanningStatus.draft: {PlanningStatus.review, PlanningStatus.archived},
    PlanningStatus.review: {PlanningStatus.draft, PlanningStatus.approved, PlanningStatus.archived},
    PlanningStatus.approved: {PlanningStatus.review, PlanningStatus.published, PlanningStatus.archived},
    PlanningStatus.published: {PlanningStatus.archived},
    PlanningStatus.archived: {PlanningStatus.draft},
}


def manager(user: User):
    if user.role not in MANAGER_ROLES:
        raise HTTPException(403, 'Rol no autorizado')


def scoped_planning(db: Session, planning_id: str, user: User) -> Planning:
    item = db.scalar(
        select(Planning).join(Teacher).where(
            Planning.id == planning_id,
            Teacher.institution_id == user.institution_id,
        )
    )
    if not item:
        raise HTTPException(404, 'Planificación no encontrada')
    return item



def save_planning_version(db: Session, item: Planning, user_id: str, summary: str | None = None):
    current = db.scalar(select(PlanningVersion.version_number).where(PlanningVersion.planning_id == item.id).order_by(PlanningVersion.version_number.desc()).limit(1)) or 0
    version = PlanningVersion(planning_id=item.id, version_number=current + 1, snapshot_json=planning_snapshot(item), change_summary=summary, created_by_user_id=user_id)
    db.add(version)
    return version


def active_template(db: Session, institution_id: str):
    return db.scalar(
        select(PlanningTemplate).where(
            PlanningTemplate.institution_id == institution_id,
            PlanningTemplate.is_active == True,
        ).order_by(PlanningTemplate.created_at.desc())
    )


@router.get('/health')
def health():
    return {'status': 'ok', 'service': 'educore-ai-api', 'version': '2.6.0-pe002-planning-lifecycle'}


@router.post('/auth/bootstrap', response_model=TokenOut, status_code=201)
def bootstrap(p: BootstrapCreate, db: Session = Depends(get_db)):
    if db.scalar(select(User.id).limit(1)):
        raise HTTPException(409, 'La plataforma ya fue inicializada')
    inst = Institution(name=p.institution_name, planning_methodology=p.methodology)
    db.add(inst)
    db.flush()
    db.add(PlanningTemplate(institution_id=inst.id))
    user = User(
        institution_id=inst.id,
        full_name=p.admin_name,
        email=p.admin_email,
        password_hash=hash_password(p.password),
        role=UserRole.admin,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return TokenOut(access_token=create_access_token(user.id))


@router.post('/auth/login', response_model=AuthTokenOut)
def login(p: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == p.email))
    if not user or not user.is_active or not verify_password(p.password, user.password_hash):
        raise HTTPException(401, 'Correo o contraseña incorrectos')
    session, access, refresh = create_session(db, user, request.headers.get('user-agent'), request.client.host if request.client else None)
    db.commit()
    return AuthTokenOut(access_token=access, refresh_token=refresh, session_id=session.id)

@router.post('/auth/refresh', response_model=AuthTokenOut)
def refresh_auth(p: RefreshRequest, db: Session = Depends(get_db)):
    result=rotate_refresh(db,p.refresh_token)
    if not result: raise HTTPException(401,'Refresh token inválido o expirado')
    session,access,refresh=result; db.commit()
    return AuthTokenOut(access_token=access,refresh_token=refresh,session_id=session.id)

@router.post('/auth/logout', status_code=204)
def logout_auth(p: LogoutRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not revoke_session(db,p.session_id,user): raise HTTPException(404,'Sesión no encontrada')
    db.commit()

@router.get('/auth/sessions', response_model=list[SessionOut])
def auth_sessions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(UserSession).where(UserSession.user_id==user.id).order_by(UserSession.created_at.desc())))

@router.post('/auth/forgot-password')
def forgot_password(p: ForgotPasswordRequest, db: Session = Depends(get_db)):
    token=issue_reset(db,p.email); db.commit()
    # Development delivery only. Production will send the token through Notification Core.
    return {'accepted':True,'reset_token':token}

@router.post('/auth/reset-password')
def reset_password(p: ResetPasswordRequest, db: Session = Depends(get_db)):
    if not consume_reset(db,p.token,p.new_password): raise HTTPException(400,'Token inválido o expirado')
    db.commit(); return {'status':'password_updated'}

@router.get('/auth/me', response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.get('/institutions', response_model=list[InstitutionOut])
def institutions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return [db.get(Institution, user.institution_id)]


@router.get('/users', response_model=list[UserOut])
def users(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    return list(db.scalars(select(User).where(User.institution_id == user.institution_id).order_by(User.full_name)))


@router.post('/users', response_model=UserOut, status_code=201)
def create_user(p: UserCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    item = User(
        institution_id=user.institution_id,
        full_name=p.full_name,
        email=p.email,
        password_hash=hash_password(p.password),
        role=p.role,
    )
    db.add(item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'El correo ya está registrado')
    db.refresh(item)
    return item


@router.patch('/users/{user_id}', response_model=UserOut)
def update_user(user_id: str, p: UserUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    item = db.scalar(select(User).where(User.id == user_id, User.institution_id == user.institution_id))
    if not item:
        raise HTTPException(404, 'Usuario no encontrado')
    data = p.model_dump(exclude_unset=True)
    password = data.pop('password', None)
    for key, value in data.items():
        setattr(item, key, value)
    if password:
        item.password_hash = hash_password(password)
    db.commit()
    db.refresh(item)
    return item


@router.post('/teachers', response_model=TeacherOut, status_code=201)
def create_teacher(p: TeacherCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if p.institution_id != user.institution_id:
        raise HTTPException(403, 'Institución no autorizada')
    item = Teacher(**p.model_dump())
    db.add(item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'El correo docente ya está registrado')
    db.refresh(item)
    return item


@router.post('/teachers/import', response_model=BulkTeacherResult)
async def import_teachers(file: UploadFile = File(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    try:
        rows, errors = parse_teacher_file(file.filename or 'docentes.xlsx', await file.read())
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    imported = skipped = 0
    for row in rows:
        if db.scalar(select(Teacher.id).where(Teacher.email == row['email'])):
            skipped += 1
            continue
        db.add(Teacher(institution_id=user.institution_id, **row))
        imported += 1
    db.commit()
    return BulkTeacherResult(imported=imported, skipped=skipped, errors=errors)


@router.get('/teachers', response_model=list[TeacherOut])
def teachers(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(Teacher).where(Teacher.institution_id == user.institution_id).order_by(Teacher.full_name)))


@router.get('/templates', response_model=list[PlanningTemplateOut])
def templates(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(PlanningTemplate).where(PlanningTemplate.institution_id == user.institution_id)))


@router.post('/templates', response_model=PlanningTemplateOut, status_code=201)
def save_template(p: PlanningTemplateCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    if p.is_active:
        for old in db.scalars(select(PlanningTemplate).where(PlanningTemplate.institution_id == user.institution_id)):
            old.is_active = False
    item = PlanningTemplate(institution_id=user.institution_id, **p.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item




# ---------------------------------------------------------------------------
# Advanced institutional templates (v1.6)
# ---------------------------------------------------------------------------

@router.get('/institutional-templates', response_model=list[InstitutionalTemplateOut])
def institutional_templates(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    return list(db.scalars(select(InstitutionalPlanningTemplate).where(
        InstitutionalPlanningTemplate.institution_id == user.institution_id
    ).order_by(InstitutionalPlanningTemplate.created_at.desc())))


@router.post('/institutional-templates', response_model=InstitutionalTemplateUploadResult, status_code=201)
async def upload_institutional_template(
    name: str = Form(...),
    file: UploadFile = File(...),
    logo: UploadFile | None = File(None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    manager(user)
    if not (file.filename or '').lower().endswith('.docx'):
        raise HTTPException(422, 'La plantilla debe estar en formato DOCX')
    content = await file.read()
    try:
        validate_docx(content)
        placeholders = discover_placeholders(content)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    logo_content = None
    logo_filename = None
    if logo:
        logo_content = await logo.read()
        logo_filename = logo.filename
        if len(logo_content) > 2 * 1024 * 1024:
            raise HTTPException(422, 'El logotipo no puede superar 2 MB')
        if not (logo.filename or '').lower().endswith(('.png', '.jpg', '.jpeg')):
            raise HTTPException(422, 'El logotipo debe ser PNG o JPG')
    item = InstitutionalPlanningTemplate(
        institution_id=user.institution_id, name=name.strip(), original_filename=file.filename or 'plantilla.docx',
        docx_content=content, logo_filename=logo_filename, logo_content=logo_content,
        created_by_user_id=user.id, is_active=False,
    )
    db.add(item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'Ya existe una plantilla institucional con ese nombre')
    db.refresh(item)
    result = InstitutionalTemplateUploadResult.model_validate(item)
    return result.model_copy(update={'placeholders': placeholders})


@router.get('/institutional-templates/{template_id}/placeholders', response_model=list[str])
def institutional_template_placeholders(template_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    item = db.scalar(select(InstitutionalPlanningTemplate).where(
        InstitutionalPlanningTemplate.id == template_id, InstitutionalPlanningTemplate.institution_id == user.institution_id
    ))
    if not item:
        raise HTTPException(404, 'Plantilla institucional no encontrada')
    return discover_placeholders(item.docx_content)


@router.put('/institutional-templates/{template_id}/configuration', response_model=InstitutionalTemplateOut)
def configure_institutional_template(template_id: str, p: InstitutionalTemplateConfiguration, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    item = db.scalar(select(InstitutionalPlanningTemplate).where(
        InstitutionalPlanningTemplate.id == template_id, InstitutionalPlanningTemplate.institution_id == user.institution_id
    ))
    if not item:
        raise HTTPException(404, 'Plantilla institucional no encontrada')
    import json
    item.field_mapping_json = json.dumps(p.field_mapping, ensure_ascii=False)
    item.signature_config_json = json.dumps([x.model_dump() for x in p.signatures], ensure_ascii=False)
    db.commit(); db.refresh(item)
    return item


@router.post('/institutional-templates/{template_id}/activate', response_model=InstitutionalTemplateOut)
def activate_institutional_template(template_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    item = db.scalar(select(InstitutionalPlanningTemplate).where(
        InstitutionalPlanningTemplate.id == template_id, InstitutionalPlanningTemplate.institution_id == user.institution_id
    ))
    if not item:
        raise HTTPException(404, 'Plantilla institucional no encontrada')
    for old in db.scalars(select(InstitutionalPlanningTemplate).where(InstitutionalPlanningTemplate.institution_id == user.institution_id)):
        old.is_active = old.id == item.id
    db.commit(); db.refresh(item)
    return item


@router.get('/plannings/{planning_id}/institutional-export.docx')
def institutional_export_docx(planning_id: str, template_id: str | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    planning = scoped_planning(db, planning_id, user)
    stmt = select(InstitutionalPlanningTemplate).where(InstitutionalPlanningTemplate.institution_id == user.institution_id)
    if template_id:
        stmt = stmt.where(InstitutionalPlanningTemplate.id == template_id)
    else:
        stmt = stmt.where(InstitutionalPlanningTemplate.is_active == True).order_by(InstitutionalPlanningTemplate.created_at.desc())
    template = db.scalar(stmt)
    if not template:
        raise HTTPException(404, 'No existe una plantilla institucional avanzada activa')
    institution = db.get(Institution, user.institution_id)
    return StreamingResponse(
        render_institutional_docx(template, planning, institution),
        media_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        headers={'Content-Disposition': f'attachment; filename="planificacion-institucional-{planning_id}.docx"'},
    )

@router.post('/curriculum', response_model=CurriculumItemOut, status_code=201)
def create_curriculum(p: CurriculumItemCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    item = CurriculumItem(**p.model_dump())
    db.add(item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'Ya existe un elemento con el mismo código y versión')
    db.refresh(item)
    return item


@router.post('/curriculum/import', response_model=CurriculumImportResult)
async def import_curriculum(file: UploadFile = File(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    raw = await file.read()
    try:
        parsed, errors = parse_curriculum_file(file.filename or 'curriculo.xlsx', raw)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    imported = skipped = 0
    code_to_item: dict[tuple[str, str], CurriculumItem] = {}
    pending_relations: list[tuple[CurriculumItem, str, str]] = []
    for row in parsed:
        data = row.data
        existing = db.scalar(select(CurriculumItem).where(
            CurriculumItem.country == data['country'],
            CurriculumItem.code == data['code'],
            CurriculumItem.version == data['version'],
        ))
        if existing:
            skipped += 1
            code_to_item[(existing.code, existing.version)] = existing
            continue
        item = CurriculumItem(**data)
        db.add(item)
        db.flush()
        code_to_item[(item.code, item.version)] = item
        imported += 1
        if row.indicator_code:
            pending_relations.append((item, row.indicator_code, item.version))
    for skill_item, indicator_code, version in pending_relations:
        indicator = code_to_item.get((indicator_code, version)) or db.scalar(select(CurriculumItem).where(
            CurriculumItem.code == indicator_code,
            CurriculumItem.version == version,
        ))
        if indicator:
            exists = db.scalar(select(CurriculumRelation.id).where(
                CurriculumRelation.source_item_id == skill_item.id,
                CurriculumRelation.target_item_id == indicator.id,
                CurriculumRelation.relation_type == 'skill_indicator',
            ))
            if not exists:
                db.add(CurriculumRelation(source_item_id=skill_item.id, target_item_id=indicator.id))
    batch = CurriculumImportBatch(
        institution_id=user.institution_id,
        filename=file.filename or 'curriculo.xlsx',
        imported_rows=imported,
        skipped_rows=skipped,
        error_rows=len(errors),
        created_by_user_id=user.id,
    )
    db.add(batch)
    db.commit()
    return CurriculumImportResult(batch_id=batch.id, imported=imported, skipped=skipped, errors=errors)


@router.get('/curriculum/facets', response_model=CurriculumFacets)
def curriculum_facets(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    def values(column):
        return sorted(str(v) for v in db.scalars(select(distinct(column)).where(column.is_not(None))) if v)
    return CurriculumFacets(
        countries=values(CurriculumItem.country),
        levels=values(CurriculumItem.level),
        subjects=values(CurriculumItem.subject),
        grades=values(CurriculumItem.grade),
        item_types=values(CurriculumItem.item_type),
        versions=values(CurriculumItem.version),
    )


@router.get('/curriculum', response_model=list[CurriculumItemOut])
def curriculum(
    q: str | None = None,
    subject: str | None = None,
    grade: str | None = None,
    item_type: str | None = None,
    version: str | None = None,
    limit: int = 200,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(CurriculumItem)
    if q:
        stmt = stmt.where(or_(CurriculumItem.code.ilike(f'%{q}%'), CurriculumItem.text.ilike(f'%{q}%')))
    if subject:
        stmt = stmt.where(CurriculumItem.subject == subject)
    if grade:
        stmt = stmt.where(CurriculumItem.grade == grade)
    if item_type:
        stmt = stmt.where(CurriculumItem.item_type == item_type)
    if version:
        stmt = stmt.where(CurriculumItem.version == version)
    return list(db.scalars(stmt.order_by(CurriculumItem.code).limit(min(limit, 1000))))


@router.post('/curriculum/relations', response_model=CurriculumRelationOut, status_code=201)
def create_relation(p: CurriculumRelationCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    source = db.get(CurriculumItem, p.source_item_id)
    target = db.get(CurriculumItem, p.target_item_id)
    if not source or not target:
        raise HTTPException(404, 'Elemento curricular no encontrado')
    item = CurriculumRelation(**p.model_dump())
    db.add(item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'La relación curricular ya existe')
    db.refresh(item)
    return item


@router.get('/curriculum/{item_id}/related', response_model=list[CurriculumItemOut])
def related_curriculum(item_id: str, relation_type: str = 'skill_indicator', user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(
        select(CurriculumItem).join(CurriculumRelation, CurriculumRelation.target_item_id == CurriculumItem.id).where(
            CurriculumRelation.source_item_id == item_id,
            CurriculumRelation.relation_type == relation_type,
        ).order_by(CurriculumItem.code)
    ))


@router.post('/plannings/draft')
def draft(methodology: str, skill: str, indicator: str, user: User = Depends(get_current_user)):
    try:
        return generate_planning_draft(methodology, skill, indicator)
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@router.post('/plannings', response_model=PlanningOut, status_code=201)
def create_planning(p: PlanningCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    teacher = db.get(Teacher, p.teacher_id)
    if not teacher or teacher.institution_id != user.institution_id:
        raise HTTPException(404, 'Docente no encontrado')
    data = p.model_dump()
    if p.skill_curriculum_id:
        skill_item = db.get(CurriculumItem, p.skill_curriculum_id)
        if not skill_item:
            raise HTTPException(404, 'Destreza curricular no encontrada')
        data['skill'] = skill_item.text
        data['competency_symbol'] = skill_item.competency_symbol or data.get('competency_symbol')
        data['insertion_symbol'] = skill_item.insertion_symbol or data.get('insertion_symbol')
    if p.indicator_curriculum_id:
        indicator_item = db.get(CurriculumItem, p.indicator_curriculum_id)
        if not indicator_item:
            raise HTTPException(404, 'Indicador curricular no encontrado')
        data['indicator'] = indicator_item.text
    item = Planning(**data, created_by_user_id=user.id)
    db.add(item)
    db.flush()
    save_planning_version(db, item, user.id, 'Creación inicial')
    db.commit()
    db.refresh(item)
    return item


@router.get('/plannings', response_model=list[PlanningOut])
def plannings(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(
        select(Planning).join(Teacher).where(Teacher.institution_id == user.institution_id).order_by(Planning.updated_at.desc())
    ))


@router.get('/plannings/{planning_id}', response_model=PlanningOut)
def planning(planning_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return scoped_planning(db, planning_id, user)


@router.patch('/plannings/{planning_id}', response_model=PlanningOut)
def update(planning_id: str, p: PlanningUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = scoped_planning(db, planning_id, user)
    try:
        assert_can_edit(item, user)
    except LifecyclePermissionError as exc:
        raise HTTPException(403, str(exc))
    except LifecycleError as exc:
        raise HTTPException(409, str(exc))
    data = p.model_dump(exclude_unset=True)
    if data.get('skill_curriculum_id'):
        skill_item = db.get(CurriculumItem, data['skill_curriculum_id'])
        if not skill_item:
            raise HTTPException(404, 'Destreza curricular no encontrada')
        data['skill'] = skill_item.text
        data['competency_symbol'] = skill_item.competency_symbol or data.get('competency_symbol')
        data['insertion_symbol'] = skill_item.insertion_symbol or data.get('insertion_symbol')
    if data.get('indicator_curriculum_id'):
        indicator_item = db.get(CurriculumItem, data['indicator_curriculum_id'])
        if not indicator_item:
            raise HTTPException(404, 'Indicador curricular no encontrado')
        data['indicator'] = indicator_item.text
    for key, value in data.items():
        setattr(item, key, value)
    quality = evaluate_planning_quality(item)
    item.quality_score = quality['score']
    save_planning_version(db, item, user.id, 'Actualización del editor profesional')
    db.commit()
    db.refresh(item)
    return item


@router.post('/plannings/{planning_id}/transition', response_model=TransitionOut)
def transition(planning_id: str, p: TransitionRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = scoped_planning(db, planning_id, user)
    action_map = {
        (PlanningStatus.draft, PlanningStatus.review): 'submit',
        (PlanningStatus.review, PlanningStatus.draft): 'return',
        (PlanningStatus.review, PlanningStatus.approved): 'approve',
        (PlanningStatus.approved, PlanningStatus.review): 'return',
        (PlanningStatus.approved, PlanningStatus.published): 'publish',
        (PlanningStatus.archived, PlanningStatus.draft): 'restore',
    }
    action = 'archive' if p.to_status == PlanningStatus.archived and item.status != PlanningStatus.archived else action_map.get((item.status, p.to_status))
    if not action:
        raise HTTPException(409, 'Transición de estado no permitida')
    return _execute_lifecycle_action(planning_id, action, PlanningLifecycleRequest(comment=p.comment), user, db)


@router.get('/plannings/{planning_id}/history', response_model=list[TransitionOut])
def history(planning_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scoped_planning(db, planning_id, user)
    return list(db.scalars(
        select(PlanningTransition).where(PlanningTransition.planning_id == planning_id).order_by(PlanningTransition.created_at)
    ))


@router.post('/planning-studio/workspaces', response_model=PlanningWorkspaceOut, status_code=201)
def create_planning_workspace(p: PlanningWorkspaceCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    planning = scoped_planning(db, p.planning_id, user)
    workspace = get_or_create_workspace(db, planning, user.id)
    workspace.active_section = p.active_section
    workspace.layout_json = json.dumps(p.layout, ensure_ascii=False)
    add_timeline(db, planning, user.id, 'workspace.opened', 'Workspace de planificación abierto', p.active_section)
    db.commit(); db.refresh(workspace)
    return workspace


@router.get('/planning-studio/plannings/{planning_id}', response_model=PlanningStudioSummary)
def planning_studio_summary(planning_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    planning = scoped_planning(db, planning_id, user)
    workspace = get_or_create_workspace(db, planning, user.id)
    recommendations = list(db.scalars(select(PlanningRecommendation).where(PlanningRecommendation.planning_id == planning_id).order_by(PlanningRecommendation.created_at.desc())))
    versions = list(db.scalars(select(PlanningVersion).where(PlanningVersion.planning_id == planning_id).order_by(PlanningVersion.version_number.desc())))
    timeline = list(db.scalars(select(PlanningTimelineEvent).where(PlanningTimelineEvent.planning_id == planning_id).order_by(PlanningTimelineEvent.created_at.desc()).limit(100)))
    db.commit(); db.refresh(workspace)
    return PlanningStudioSummary(planning=planning, workspace=workspace, quality=evaluate_planning_quality(planning), recommendations=recommendations, versions=versions, timeline=timeline)


@router.patch('/planning-studio/plannings/{planning_id}/autosave', response_model=PlanningStudioSummary)
def planning_studio_autosave(planning_id: str, p: PlanningAutosaveRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    planning = scoped_planning(db, planning_id, user)
    try:
        assert_can_edit(planning, user)
    except LifecyclePermissionError as exc:
        raise HTTPException(403, str(exc))
    except LifecycleError as exc:
        raise HTTPException(409, str(exc))
    workspace = get_or_create_workspace(db, planning, user.id)
    try:
        changed = studio_autosave(db, planning, workspace, p.changes.model_dump(exclude_unset=True), user.id, p.active_section, p.expected_sequence)
    except ValueError as exc:
        raise HTTPException(409, str(exc))
    if changed:
        save_planning_version(db, planning, user.id, 'Autoguardado: ' + ', '.join(changed))
    db.commit(); db.refresh(planning); db.refresh(workspace)
    recommendations = list(db.scalars(select(PlanningRecommendation).where(PlanningRecommendation.planning_id == planning_id).order_by(PlanningRecommendation.created_at.desc())))
    versions = list(db.scalars(select(PlanningVersion).where(PlanningVersion.planning_id == planning_id).order_by(PlanningVersion.version_number.desc())))
    timeline = list(db.scalars(select(PlanningTimelineEvent).where(PlanningTimelineEvent.planning_id == planning_id).order_by(PlanningTimelineEvent.created_at.desc()).limit(100)))
    return PlanningStudioSummary(planning=planning, workspace=workspace, quality=evaluate_planning_quality(planning), recommendations=recommendations, versions=versions, timeline=timeline)


@router.post('/planning-studio/plannings/{planning_id}/recommendations/generate', response_model=list[PlanningRecommendationOut])
def generate_studio_recommendations(planning_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    planning = scoped_planning(db, planning_id, user)
    existing = {(r.section, r.title) for r in db.scalars(select(PlanningRecommendation).where(PlanningRecommendation.planning_id == planning_id, PlanningRecommendation.status == PlanningRecommendationStatus.pending))}
    created=[]
    for data in generate_recommendations(planning):
        if (data['section'], data['title']) in existing: continue
        item=PlanningRecommendation(institution_id=user.institution_id, planning_id=planning_id, created_by_user_id=user.id, **data)
        db.add(item); created.append(item)
    add_timeline(db, planning, user.id, 'recommendations.generated', f'{len(created)} recomendaciones generadas', metadata={'count':len(created)})
    db.commit()
    for item in created: db.refresh(item)
    return created


@router.post('/planning-studio/recommendations/{recommendation_id}/action', response_model=PlanningRecommendationOut)
def act_on_studio_recommendation(recommendation_id: str, p: PlanningRecommendationAction, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item=db.scalar(select(PlanningRecommendation).where(PlanningRecommendation.id==recommendation_id, PlanningRecommendation.institution_id==user.institution_id))
    if not item: raise HTTPException(404, 'Recomendación no encontrada')
    planning=scoped_planning(db,item.planning_id,user)
    if p.action not in {'accept','dismiss'}: raise HTTPException(422, 'Acción no válida')
    item.status=PlanningRecommendationStatus.accepted if p.action=='accept' else PlanningRecommendationStatus.dismissed
    item.resolved_by_user_id=user.id; item.resolved_at=datetime.utcnow()
    if p.action=='accept' and item.proposed_value and hasattr(planning,item.section):
        setattr(planning,item.section,item.proposed_value)
        planning.quality_score=evaluate_planning_quality(planning)['score']
        save_planning_version(db,planning,user.id,f'Recomendación aceptada: {item.title}')
    add_timeline(db,planning,user.id,f'recommendation.{p.action}',f'Recomendación {"aceptada" if p.action=="accept" else "descartada"}: {item.title}',item.section)
    db.commit(); db.refresh(item); return item


@router.post('/planning-studio/plannings/{planning_id}/versions/{version_id}/restore', response_model=PlanningOut)
def restore_planning_version(planning_id: str, version_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    planning=scoped_planning(db,planning_id,user)
    try:
        assert_can_edit(planning, user)
    except LifecyclePermissionError as exc:
        raise HTTPException(403, str(exc))
    except LifecycleError as exc:
        raise HTTPException(409, str(exc))
    version=db.scalar(select(PlanningVersion).where(PlanningVersion.id==version_id,PlanningVersion.planning_id==planning_id))
    if not version: raise HTTPException(404,'Versión no encontrada')
    snapshot=json.loads(version.snapshot_json)
    for field,value in snapshot.items():
        if field!='status' and hasattr(planning,field): setattr(planning,field,value)
    planning.quality_score=evaluate_planning_quality(planning)['score']
    save_planning_version(db,planning,user.id,f'Restauración de versión {version.version_number}')
    add_timeline(db,planning,user.id,'version.restored',f'Versión {version.version_number} restaurada',metadata={'version_id':version.id})
    db.commit(); db.refresh(planning); return planning


@router.post('/planning-studio/plannings/{planning_id}/submit', response_model=TransitionOut)
def submit_from_planning_studio(planning_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    planning=scoped_planning(db,planning_id,user)
    try:
        change=lifecycle_transition(db, planning, user, 'submit', 'Enviado desde Professional Planning Studio', 70)
    except LifecyclePermissionError as exc:
        raise HTTPException(403, str(exc))
    except LifecycleError as exc:
        raise HTTPException(409, str(exc))
    add_timeline(db,planning,user.id,'workflow.submitted','Planificación enviada a revisión desde el Studio')
    db.commit(); db.refresh(change); return change


@router.get('/plannings/{planning_id}/versions', response_model=list[PlanningVersionOut])
def planning_versions(planning_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scoped_planning(db, planning_id, user)
    return list(db.scalars(select(PlanningVersion).where(PlanningVersion.planning_id == planning_id).order_by(PlanningVersion.version_number.desc())))


@router.get('/plannings/{planning_id}/quality', response_model=PlanningQualityReport)
def planning_quality(planning_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return evaluate_planning_quality(scoped_planning(db, planning_id, user))


@router.post('/plannings/{planning_id}/comments', response_model=PlanningCommentOut, status_code=201)
def add_planning_comment(planning_id: str, p: PlanningCommentCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scoped_planning(db, planning_id, user)
    item = PlanningComment(planning_id=planning_id, author_user_id=user.id, body=p.body)
    db.add(item); db.commit(); db.refresh(item)
    return item


@router.get('/plannings/{planning_id}/comments', response_model=list[PlanningCommentOut])
def planning_comments(planning_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scoped_planning(db, planning_id, user)
    return list(db.scalars(select(PlanningComment).where(PlanningComment.planning_id == planning_id).order_by(PlanningComment.created_at)))


@router.post('/plannings/{planning_id}/comments/{comment_id}/resolve', response_model=PlanningCommentOut)
def resolve_planning_comment(planning_id: str, comment_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scoped_planning(db, planning_id, user)
    item = db.scalar(select(PlanningComment).where(PlanningComment.id == comment_id, PlanningComment.planning_id == planning_id))
    if not item: raise HTTPException(404, 'Observación no encontrada')
    if user.role not in MANAGER_ROLES and item.author_user_id != user.id: raise HTTPException(403, 'No autorizado para resolver esta observación')
    item.is_resolved=True; item.resolved_by_user_id=user.id; item.resolved_at=datetime.utcnow()
    db.commit(); db.refresh(item); return item


@router.post('/plannings/{planning_id}/instruments', response_model=EvaluationInstrumentOut, status_code=201)
def create_evaluation_instrument(planning_id: str, p: EvaluationInstrumentCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scoped_planning(db, planning_id, user)
    import json
    item=EvaluationInstrument(planning_id=planning_id,name=p.name,instrument_type=p.instrument_type,instructions=p.instructions,criteria_json=json.dumps([c.model_dump() for c in p.criteria],ensure_ascii=False),max_score=p.max_score,created_by_user_id=user.id)
    db.add(item); db.commit(); db.refresh(item); return item


@router.get('/plannings/{planning_id}/instruments', response_model=list[EvaluationInstrumentOut])
def evaluation_instruments(planning_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scoped_planning(db, planning_id, user)
    return list(db.scalars(select(EvaluationInstrument).where(EvaluationInstrument.planning_id == planning_id).order_by(EvaluationInstrument.created_at)))


@router.get('/plannings/{planning_id}/export.docx')
def export_docx(planning_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = scoped_planning(db, planning_id, user)
    institution = db.get(Institution, user.institution_id)
    template = active_template(db, user.institution_id)
    return StreamingResponse(
        planning_to_docx(item, institution, template),
        media_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        headers={'Content-Disposition': f'attachment; filename="planificacion-{planning_id}.docx"'},
    )


@router.get('/plannings/{planning_id}/export.pdf')
def export_pdf(planning_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = scoped_planning(db, planning_id, user)
    institution = db.get(Institution, user.institution_id)
    template = active_template(db, user.institution_id)
    return StreamingResponse(
        planning_to_pdf(item, institution, template),
        media_type='application/pdf',
        headers={'Content-Disposition': f'attachment; filename="planificacion-{planning_id}.pdf"'},
    )

# ---------------------------------------------------------------------------
# Academic Operations Foundation (v0.6)
# ---------------------------------------------------------------------------

def scoped_period(db: Session, period_id: str, user: User) -> AcademicPeriod:
    item = db.scalar(select(AcademicPeriod).where(AcademicPeriod.id == period_id, AcademicPeriod.institution_id == user.institution_id))
    if not item:
        raise HTTPException(404, 'Período académico no encontrado')
    return item


def scoped_course(db: Session, course_id: str, user: User) -> CourseGroup:
    item = db.scalar(select(CourseGroup).where(CourseGroup.id == course_id, CourseGroup.institution_id == user.institution_id))
    if not item:
        raise HTTPException(404, 'Curso o paralelo no encontrado')
    return item


def scoped_student(db: Session, student_id: str, user: User) -> Student:
    item = db.scalar(select(Student).where(Student.id == student_id, Student.institution_id == user.institution_id))
    if not item:
        raise HTTPException(404, 'Estudiante no encontrado')
    return item


@router.get('/academic/dashboard', response_model=AcademicDashboardOut)
def academic_dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    periods = len(list(db.scalars(select(AcademicPeriod.id).where(AcademicPeriod.institution_id == user.institution_id))))
    groups = len(list(db.scalars(select(CourseGroup.id).where(CourseGroup.institution_id == user.institution_id))))
    students = len(list(db.scalars(select(Student.id).where(Student.institution_id == user.institution_id, Student.is_active == True))))
    enrollments = len(list(db.scalars(select(Enrollment.id).where(Enrollment.institution_id == user.institution_id, Enrollment.status == EnrollmentStatus.active))))
    sessions = len(list(db.scalars(select(AttendanceSession.id).where(AttendanceSession.institution_id == user.institution_id))))
    grades = len(list(db.scalars(select(GradeEntry.id).where(GradeEntry.institution_id == user.institution_id))))
    records = list(db.scalars(select(AttendanceRecord).where(AttendanceRecord.institution_id == user.institution_id)))
    attended = sum(1 for r in records if r.status in {AttendanceStatus.present, AttendanceStatus.late})
    rate = round((attended / len(records) * 100), 2) if records else 0.0
    return AcademicDashboardOut(periods=periods, course_groups=groups, students=students, active_enrollments=enrollments, attendance_sessions=sessions, grade_entries=grades, attendance_rate=rate)


@router.post('/academic/periods', response_model=AcademicPeriodOut, status_code=201)
def create_academic_period(p: AcademicPeriodCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    if p.end_date <= p.start_date:
        raise HTTPException(422, 'La fecha final debe ser posterior a la fecha inicial')
    if p.status == AcademicPeriodStatus.active:
        for current in db.scalars(select(AcademicPeriod).where(AcademicPeriod.institution_id == user.institution_id, AcademicPeriod.status == AcademicPeriodStatus.active)):
            current.status = AcademicPeriodStatus.closed
    item = AcademicPeriod(institution_id=user.institution_id, **p.model_dump())
    db.add(item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'Ya existe un período con ese nombre')
    db.refresh(item)
    return item


@router.get('/academic/periods', response_model=list[AcademicPeriodOut])
def academic_periods(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(AcademicPeriod).where(AcademicPeriod.institution_id == user.institution_id).order_by(AcademicPeriod.start_date.desc())))


@router.post('/academic/course-groups', response_model=CourseGroupOut, status_code=201)
def create_course_group(p: CourseGroupCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    scoped_period(db, p.academic_period_id, user)
    if p.tutor_teacher_id:
        teacher = db.get(Teacher, p.tutor_teacher_id)
        if not teacher or teacher.institution_id != user.institution_id:
            raise HTTPException(404, 'Docente tutor no encontrado')
    item = CourseGroup(institution_id=user.institution_id, **p.model_dump())
    db.add(item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'El curso y paralelo ya existe para ese período')
    db.refresh(item)
    return item


@router.get('/academic/course-groups', response_model=list[CourseGroupOut])
def course_groups(period_id: str | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(CourseGroup).where(CourseGroup.institution_id == user.institution_id)
    if period_id:
        stmt = stmt.where(CourseGroup.academic_period_id == period_id)
    return list(db.scalars(stmt.order_by(CourseGroup.grade, CourseGroup.parallel)))


@router.post('/academic/students', response_model=StudentOut, status_code=201)
def create_student(p: StudentCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = Student(institution_id=user.institution_id, **p.model_dump())
    db.add(item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'La identificación del estudiante ya está registrada')
    db.refresh(item)
    return item


@router.get('/academic/students', response_model=list[StudentOut])
def students(q: str | None = None, active: bool | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(Student).where(Student.institution_id == user.institution_id)
    if q:
        stmt = stmt.where(or_(Student.identification.ilike(f'%{q}%'), Student.full_name.ilike(f'%{q}%')))
    if active is not None:
        stmt = stmt.where(Student.is_active == active)
    return list(db.scalars(stmt.order_by(Student.full_name)))


@router.patch('/academic/students/{student_id}', response_model=StudentOut)
def update_student(student_id: str, p: StudentUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = scoped_student(db, student_id, user)
    for key, value in p.model_dump(exclude_unset=True).items():
        setattr(item, key, value)
    db.commit(); db.refresh(item)
    return item


@router.post('/academic/students/import', response_model=StudentImportResult)
async def import_students(file: UploadFile = File(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    filename = (file.filename or '').lower()
    raw = await file.read()
    rows: list[dict] = []
    errors: list[str] = []
    if filename.endswith('.csv'):
        text = raw.decode('utf-8-sig')
        rows = list(csv.DictReader(StringIO(text)))
    elif filename.endswith('.xlsx'):
        from openpyxl import load_workbook
        wb = load_workbook(BytesIO(raw), read_only=True, data_only=True)
        ws = wb.active
        values = list(ws.iter_rows(values_only=True))
        if values:
            headers = [str(x or '').strip().lower() for x in values[0]]
            rows = [dict(zip(headers, row)) for row in values[1:]]
    else:
        raise HTTPException(422, 'Formato no soportado. Use CSV o XLSX')
    imported = skipped = 0
    for number, row in enumerate(rows, start=2):
        identification = str(row.get('identificacion') or row.get('identification') or '').strip()
        full_name = str(row.get('nombre') or row.get('full_name') or '').strip()
        if not identification or not full_name:
            errors.append(f'Fila {number}: identificación y nombre son obligatorios')
            continue
        if db.scalar(select(Student.id).where(Student.institution_id == user.institution_id, Student.identification == identification)):
            skipped += 1
            continue
        support = str(row.get('nee') or row.get('necesidades_educativas') or '').strip().lower() in {'1','si','sí','true','x'}
        db.add(Student(
            institution_id=user.institution_id,
            identification=identification,
            full_name=full_name,
            email=(str(row.get('correo') or '').strip() or None),
            guardian_name=(str(row.get('representante') or '').strip() or None),
            guardian_phone=(str(row.get('telefono') or '').strip() or None),
            has_educational_support_needs=support,
            adaptation_grade=(str(row.get('grado_adaptacion') or '').strip() or None),
        ))
        imported += 1
    db.commit()
    return StudentImportResult(imported=imported, skipped=skipped, errors=errors)


@router.post('/academic/enrollments', response_model=EnrollmentOut, status_code=201)
def create_enrollment(p: EnrollmentCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scoped_student(db, p.student_id, user)
    course = scoped_course(db, p.course_group_id, user)
    active_count = len(list(db.scalars(select(Enrollment.id).where(Enrollment.course_group_id == course.id, Enrollment.status == EnrollmentStatus.active))))
    if active_count >= course.capacity:
        raise HTTPException(409, 'El curso alcanzó su capacidad máxima')
    item = Enrollment(institution_id=user.institution_id, **p.model_dump())
    db.add(item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'El estudiante ya está matriculado en este curso')
    db.refresh(item)
    return item


@router.get('/academic/enrollments', response_model=list[EnrollmentOut])
def enrollments(course_group_id: str | None = None, student_id: str | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(Enrollment).where(Enrollment.institution_id == user.institution_id)
    if course_group_id: stmt = stmt.where(Enrollment.course_group_id == course_group_id)
    if student_id: stmt = stmt.where(Enrollment.student_id == student_id)
    return list(db.scalars(stmt.order_by(Enrollment.enrollment_date.desc())))


@router.post('/academic/attendance/sessions', response_model=AttendanceSessionOut, status_code=201)
def create_attendance_session(p: AttendanceSessionCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scoped_course(db, p.course_group_id, user)
    if p.teacher_id:
        teacher = db.get(Teacher, p.teacher_id)
        if not teacher or teacher.institution_id != user.institution_id:
            raise HTTPException(404, 'Docente no encontrado')
    item = AttendanceSession(institution_id=user.institution_id, created_by_user_id=user.id, **p.model_dump())
    db.add(item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'Ya existe una sesión de asistencia para la fecha, curso y asignatura')
    db.refresh(item)
    return item


@router.get('/academic/attendance/sessions', response_model=list[AttendanceSessionOut])
def attendance_sessions(course_group_id: str | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(AttendanceSession).where(AttendanceSession.institution_id == user.institution_id)
    if course_group_id: stmt = stmt.where(AttendanceSession.course_group_id == course_group_id)
    return list(db.scalars(stmt.order_by(AttendanceSession.session_date.desc())))


@router.put('/academic/attendance/sessions/{session_id}/records', response_model=list[AttendanceRecordOut])
def upsert_attendance(session_id: str, p: AttendanceBulkUpsert, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    session = db.scalar(select(AttendanceSession).where(AttendanceSession.id == session_id, AttendanceSession.institution_id == user.institution_id))
    if not session:
        raise HTTPException(404, 'Sesión de asistencia no encontrada')
    enrolled_ids = set(db.scalars(select(Enrollment.student_id).where(Enrollment.course_group_id == session.course_group_id, Enrollment.status == EnrollmentStatus.active)))
    output = []
    for row in p.records:
        if row.student_id not in enrolled_ids:
            raise HTTPException(422, 'Uno de los estudiantes no pertenece al curso')
        record = db.scalar(select(AttendanceRecord).where(AttendanceRecord.attendance_session_id == session.id, AttendanceRecord.student_id == row.student_id))
        if record:
            record.status = row.status; record.observation = row.observation; record.recorded_at = datetime.utcnow()
        else:
            record = AttendanceRecord(institution_id=user.institution_id, attendance_session_id=session.id, **row.model_dump())
            db.add(record)
        output.append(record)
    db.commit()
    for record in output: db.refresh(record)
    return output


@router.get('/academic/attendance/sessions/{session_id}/records', response_model=list[AttendanceRecordOut])
def attendance_records(session_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    session = db.scalar(select(AttendanceSession.id).where(AttendanceSession.id == session_id, AttendanceSession.institution_id == user.institution_id))
    if not session: raise HTTPException(404, 'Sesión de asistencia no encontrada')
    return list(db.scalars(select(AttendanceRecord).where(AttendanceRecord.attendance_session_id == session_id)))


@router.post('/academic/grade-categories', response_model=GradeCategoryOut, status_code=201)
def create_grade_category(p: GradeCategoryCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user); scoped_period(db, p.academic_period_id, user)
    item = GradeCategory(institution_id=user.institution_id, **p.model_dump())
    db.add(item)
    try: db.commit()
    except IntegrityError:
        db.rollback(); raise HTTPException(409, 'La categoría de calificación ya existe')
    db.refresh(item); return item


@router.get('/academic/grade-categories', response_model=list[GradeCategoryOut])
def grade_categories(period_id: str | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(GradeCategory).where(GradeCategory.institution_id == user.institution_id)
    if period_id: stmt = stmt.where(GradeCategory.academic_period_id == period_id)
    return list(db.scalars(stmt.order_by(GradeCategory.name)))


@router.post('/academic/grades', response_model=GradeEntryOut, status_code=201)
def create_grade_entry(p: GradeEntryCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scoped_student(db, p.student_id, user); scoped_course(db, p.course_group_id, user)
    category = db.scalar(select(GradeCategory).where(GradeCategory.id == p.grade_category_id, GradeCategory.institution_id == user.institution_id))
    if not category: raise HTTPException(404, 'Categoría de calificación no encontrada')
    if p.score > category.maximum_score:
        raise HTTPException(422, f'La calificación no puede superar {category.maximum_score}')
    data = p.model_dump(); data['score'] = str(p.score)
    item = GradeEntry(institution_id=user.institution_id, **data)
    db.add(item)
    try: db.commit()
    except IntegrityError:
        db.rollback(); raise HTTPException(409, 'La calificación ya está registrada para esta actividad')
    db.refresh(item); return item


@router.get('/academic/grades', response_model=list[GradeEntryOut])
def grade_entries(course_group_id: str | None = None, student_id: str | None = None, subject: str | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(GradeEntry).where(GradeEntry.institution_id == user.institution_id)
    if course_group_id: stmt = stmt.where(GradeEntry.course_group_id == course_group_id)
    if student_id: stmt = stmt.where(GradeEntry.student_id == student_id)
    if subject: stmt = stmt.where(GradeEntry.subject == subject)
    return list(db.scalars(stmt.order_by(GradeEntry.recorded_at.desc())))

# Academic Core Domain (ACD)
ACADEMIC_YEAR_TRANSITIONS = {
    AcademicYearStatus.draft: {AcademicYearStatus.active, AcademicYearStatus.archived},
    AcademicYearStatus.active: {AcademicYearStatus.closed},
    AcademicYearStatus.closed: {AcademicYearStatus.archived},
    AcademicYearStatus.archived: set(),
}


def scoped_academic_year(db: Session, year_id: str, user: User) -> AcademicYear:
    item = db.scalar(select(AcademicYear).where(AcademicYear.id == year_id, AcademicYear.institution_id == user.institution_id))
    if not item:
        raise HTTPException(404, 'Año lectivo no encontrado')
    return item


def record_academic_event(db: Session, user: User, aggregate_type: str, aggregate_id: str, event_name: str, payload: str = '{}'):
    db.add(AcademicDomainEvent(
        institution_id=user.institution_id,
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        event_name=event_name,
        payload=payload,
        actor_user_id=user.id,
    ))


@router.post('/academic-core/years', response_model=AcademicYearOut, status_code=201)
def create_academic_year(p: AcademicYearCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    if p.end_date <= p.start_date:
        raise HTTPException(422, 'La fecha final debe ser posterior a la fecha inicial')
    if p.status == AcademicYearStatus.active:
        active = db.scalar(select(AcademicYear).where(AcademicYear.institution_id == user.institution_id, AcademicYear.status == AcademicYearStatus.active))
        if active:
            raise HTTPException(409, 'Ya existe un año lectivo activo')
    item = AcademicYear(institution_id=user.institution_id, **p.model_dump())
    db.add(item); db.flush()
    record_academic_event(db, user, 'AcademicYear', item.id, 'AcademicYearCreated')
    db.commit(); db.refresh(item)
    return item


@router.get('/academic-core/years', response_model=list[AcademicYearOut])
def list_academic_years(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(AcademicYear).where(AcademicYear.institution_id == user.institution_id).order_by(AcademicYear.start_date.desc())))


@router.post('/academic-core/years/{year_id}/transition', response_model=AcademicYearOut)
def transition_academic_year(year_id: str, p: AcademicYearTransition, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    item = scoped_academic_year(db, year_id, user)
    if p.to_status not in ACADEMIC_YEAR_TRANSITIONS[item.status]:
        raise HTTPException(409, f'Transición no permitida: {item.status.value} → {p.to_status.value}')
    if p.to_status == AcademicYearStatus.active:
        active = db.scalar(select(AcademicYear).where(AcademicYear.institution_id == user.institution_id, AcademicYear.status == AcademicYearStatus.active, AcademicYear.id != item.id))
        if active:
            raise HTTPException(409, 'Ya existe un año lectivo activo')
    previous = item.status
    item.status = p.to_status
    record_academic_event(db, user, 'AcademicYear', item.id, f'AcademicYear{p.to_status.value.title()}', f'{{"from":"{previous.value}","comment":{p.comment!r}}}')
    db.commit(); db.refresh(item)
    return item


@router.post('/academic-core/stages', response_model=AcademicStageOut, status_code=201)
def create_academic_stage(p: AcademicStageCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    year = scoped_academic_year(db, p.academic_year_id, user)
    if year.status in {AcademicYearStatus.closed, AcademicYearStatus.archived}:
        raise HTTPException(409, 'No se puede modificar un año lectivo cerrado')
    if p.start_date < year.start_date or p.end_date > year.end_date or p.end_date <= p.start_date:
        raise HTTPException(422, 'Las fechas de la etapa deben estar dentro del año lectivo')
    if p.parent_stage_id:
        parent = db.scalar(select(AcademicStage).where(AcademicStage.id == p.parent_stage_id, AcademicStage.institution_id == user.institution_id))
        if not parent or parent.academic_year_id != year.id or parent.stage_type != AcademicStageType.term:
            raise HTTPException(422, 'El parcial debe pertenecer a un término válido')
        if p.start_date < parent.start_date or p.end_date > parent.end_date:
            raise HTTPException(422, 'El parcial debe estar dentro de las fechas del término')
    item = AcademicStage(institution_id=user.institution_id, **p.model_dump())
    db.add(item); db.flush()
    record_academic_event(db, user, 'AcademicStage', item.id, 'AcademicStageCreated')
    db.commit(); db.refresh(item)
    return item


@router.get('/academic-core/stages', response_model=list[AcademicStageOut])
def list_academic_stages(academic_year_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scoped_academic_year(db, academic_year_id, user)
    return list(db.scalars(select(AcademicStage).where(AcademicStage.institution_id == user.institution_id, AcademicStage.academic_year_id == academic_year_id).order_by(AcademicStage.start_date)))


@router.post('/academic-core/weeks', response_model=AcademicWeekOut, status_code=201)
def create_academic_week(p: AcademicWeekCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    year = scoped_academic_year(db, p.academic_year_id, user)
    if p.start_date < year.start_date or p.end_date > year.end_date or p.end_date <= p.start_date:
        raise HTTPException(422, 'La semana debe estar dentro del año lectivo')
    item = AcademicWeek(institution_id=user.institution_id, **p.model_dump())
    db.add(item); db.flush()
    record_academic_event(db, user, 'AcademicWeek', item.id, 'AcademicWeekCreated')
    db.commit(); db.refresh(item)
    return item


@router.get('/academic-core/weeks', response_model=list[AcademicWeekOut])
def list_academic_weeks(academic_year_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scoped_academic_year(db, academic_year_id, user)
    return list(db.scalars(select(AcademicWeek).where(AcademicWeek.institution_id == user.institution_id, AcademicWeek.academic_year_id == academic_year_id).order_by(AcademicWeek.number)))


@router.post('/academic-core/calendar-events', response_model=CalendarEventOut, status_code=201)
def create_calendar_event(p: CalendarEventCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    year = scoped_academic_year(db, p.academic_year_id, user)
    if p.end_at < p.start_at or p.start_at < year.start_date or p.end_at > year.end_date:
        raise HTTPException(422, 'El evento debe estar dentro del año lectivo')
    item = AcademicCalendarEvent(institution_id=user.institution_id, **p.model_dump())
    db.add(item); db.flush()
    record_academic_event(db, user, 'AcademicCalendarEvent', item.id, 'AcademicCalendarEventCreated')
    db.commit(); db.refresh(item)
    return item


@router.get('/academic-core/calendar-events', response_model=list[CalendarEventOut])
def list_calendar_events(academic_year_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scoped_academic_year(db, academic_year_id, user)
    return list(db.scalars(select(AcademicCalendarEvent).where(AcademicCalendarEvent.institution_id == user.institution_id, AcademicCalendarEvent.academic_year_id == academic_year_id).order_by(AcademicCalendarEvent.start_at)))


@router.get('/academic-core/summary', response_model=AcademicCoreSummary)
def academic_core_summary(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    years = list(db.scalars(select(AcademicYear).where(AcademicYear.institution_id == user.institution_id)))
    stages = list(db.scalars(select(AcademicStage).where(AcademicStage.institution_id == user.institution_id)))
    weeks = list(db.scalars(select(AcademicWeek).where(AcademicWeek.institution_id == user.institution_id)))
    events = list(db.scalars(select(AcademicCalendarEvent).where(AcademicCalendarEvent.institution_id == user.institution_id)))
    return AcademicCoreSummary(
        academic_years=len(years), active_years=sum(y.status == AcademicYearStatus.active for y in years),
        terms=sum(s.stage_type == AcademicStageType.term for s in stages),
        partials=sum(s.stage_type == AcademicStageType.partial for s in stages),
        weeks=len(weeks), calendar_events=len(events),
        instructional_days_planned=sum(w.instructional_days for w in weeks),
    )


@router.get('/academic-core/domain-events', response_model=list[AcademicDomainEventOut])
def academic_domain_events(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    return list(db.scalars(select(AcademicDomainEvent).where(AcademicDomainEvent.institution_id == user.institution_id).order_by(AcademicDomainEvent.occurred_at.desc()).limit(200)))


# Academic Structure Domain (ASD)
def scoped_structure(db: Session, model, item_id: str, user: User, label: str):
    item = db.scalar(select(model).where(model.id == item_id, model.institution_id == user.institution_id))
    if not item:
        raise HTTPException(404, f'{label} no encontrado')
    return item

@router.post('/academic-structure/campuses', response_model=CampusOut, status_code=201)
def create_campus(p: CampusCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user); item=Campus(institution_id=user.institution_id, **p.model_dump()); db.add(item)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,'El código de sede ya existe')
    db.refresh(item); record_academic_event(db,user,'Campus',item.id,'CampusCreated'); db.commit(); return item

@router.get('/academic-structure/campuses', response_model=list[CampusOut])
def list_campuses(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(Campus).where(Campus.institution_id==user.institution_id).order_by(Campus.name)))

@router.post('/academic-structure/shifts', response_model=AcademicShiftOut, status_code=201)
def create_shift(p: AcademicShiftCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    if p.end_time <= p.start_time: raise HTTPException(422,'La hora final debe ser posterior a la inicial')
    item=AcademicShift(institution_id=user.institution_id,**p.model_dump()); db.add(item)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,'El código de jornada ya existe')
    db.refresh(item); return item

@router.get('/academic-structure/shifts', response_model=list[AcademicShiftOut])
def list_shifts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(AcademicShift).where(AcademicShift.institution_id==user.institution_id).order_by(AcademicShift.start_time)))

@router.post('/academic-structure/levels', response_model=EducationLevelOut, status_code=201)
def create_level(p: EducationLevelCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    if p.parent_id: scoped_structure(db,EducationLevel,p.parent_id,user,'Nivel padre')
    item=EducationLevel(institution_id=user.institution_id,**p.model_dump()); db.add(item)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,'El código de nivel ya existe')
    db.refresh(item); return item

@router.get('/academic-structure/levels', response_model=list[EducationLevelOut])
def list_levels(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(EducationLevel).where(EducationLevel.institution_id==user.institution_id).order_by(EducationLevel.sequence)))

@router.post('/academic-structure/grades', response_model=GradeDefinitionOut, status_code=201)
def create_grade(p: GradeDefinitionCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user); scoped_structure(db,EducationLevel,p.education_level_id,user,'Nivel educativo')
    if p.minimum_age is not None and p.maximum_age is not None and p.maximum_age < p.minimum_age: raise HTTPException(422,'La edad máxima no puede ser menor que la mínima')
    item=GradeDefinition(institution_id=user.institution_id,**p.model_dump()); db.add(item)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,'El código de grado ya existe')
    db.refresh(item); return item

@router.get('/academic-structure/grades', response_model=list[GradeDefinitionOut])
def list_grades(level_id: str|None=None,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    stmt=select(GradeDefinition).where(GradeDefinition.institution_id==user.institution_id)
    if level_id: stmt=stmt.where(GradeDefinition.education_level_id==level_id)
    return list(db.scalars(stmt.order_by(GradeDefinition.sequence)))

@router.post('/academic-structure/spaces', response_model=LearningSpaceOut, status_code=201)
def create_space(p: LearningSpaceCreate,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    manager(user); scoped_structure(db,Campus,p.campus_id,user,'Sede')
    item=LearningSpace(institution_id=user.institution_id,**p.model_dump()); db.add(item)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,'El código de espacio ya existe en la sede')
    db.refresh(item); return item

@router.get('/academic-structure/spaces', response_model=list[LearningSpaceOut])
def list_spaces(campus_id: str|None=None,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    stmt=select(LearningSpace).where(LearningSpace.institution_id==user.institution_id)
    if campus_id: stmt=stmt.where(LearningSpace.campus_id==campus_id)
    return list(db.scalars(stmt.order_by(LearningSpace.name)))

@router.post('/academic-structure/sections', response_model=ClassSectionOut, status_code=201)
def create_section(p: ClassSectionCreate,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    manager(user); year=scoped_academic_year(db,p.academic_year_id,user)
    if year.status==AcademicYearStatus.archived: raise HTTPException(409,'No se pueden crear paralelos en un año archivado')
    scoped_structure(db,GradeDefinition,p.grade_definition_id,user,'Grado'); scoped_structure(db,Campus,p.campus_id,user,'Sede'); scoped_structure(db,AcademicShift,p.shift_id,user,'Jornada')
    if p.learning_space_id:
        space=scoped_structure(db,LearningSpace,p.learning_space_id,user,'Espacio')
        if space.campus_id!=p.campus_id: raise HTTPException(422,'El espacio no pertenece a la sede seleccionada')
        if p.capacity>space.capacity: raise HTTPException(422,'La capacidad del paralelo supera la capacidad del espacio')
    if p.tutor_teacher_id:
        t=db.scalar(select(Teacher).where(Teacher.id==p.tutor_teacher_id,Teacher.institution_id==user.institution_id))
        if not t: raise HTTPException(404,'Docente tutor no encontrado')
    item=ClassSection(institution_id=user.institution_id,**p.model_dump()); db.add(item)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,'El paralelo ya existe para el año, grado y jornada')
    db.refresh(item); record_academic_event(db,user,'ClassSection',item.id,'ClassSectionCreated'); db.commit(); return item

@router.get('/academic-structure/sections', response_model=list[ClassSectionOut])
def list_sections(academic_year_id: str|None=None,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    stmt=select(ClassSection).where(ClassSection.institution_id==user.institution_id)
    if academic_year_id: stmt=stmt.where(ClassSection.academic_year_id==academic_year_id)
    return list(db.scalars(stmt.order_by(ClassSection.parallel)))

@router.get('/academic-structure/summary', response_model=AcademicStructureSummary)
def structure_summary(user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    campuses=list(db.scalars(select(Campus).where(Campus.institution_id==user.institution_id)))
    shifts=list(db.scalars(select(AcademicShift).where(AcademicShift.institution_id==user.institution_id)))
    levels=list(db.scalars(select(EducationLevel).where(EducationLevel.institution_id==user.institution_id)))
    grades=list(db.scalars(select(GradeDefinition).where(GradeDefinition.institution_id==user.institution_id)))
    spaces=list(db.scalars(select(LearningSpace).where(LearningSpace.institution_id==user.institution_id)))
    sections=list(db.scalars(select(ClassSection).where(ClassSection.institution_id==user.institution_id)))
    return AcademicStructureSummary(campuses=len(campuses),shifts=len(shifts),levels=len(levels),grades=len(grades),learning_spaces=len(spaces),class_sections=len(sections),total_capacity=sum(x.capacity for x in sections))


def scoped_teacher(db: Session, teacher_id: str, user: User) -> Teacher:
    item = db.scalar(select(Teacher).where(Teacher.id == teacher_id, Teacher.institution_id == user.institution_id))
    if not item: raise HTTPException(404, 'Docente no encontrado')
    return item

def workload_policy_for(db: Session, year_id: str, user: User):
    return db.scalar(select(WorkloadPolicy).where(WorkloadPolicy.institution_id==user.institution_id, WorkloadPolicy.academic_year_id==year_id))

def teacher_load(db: Session, teacher_id: str, year_id: str, institution_id: str):
    teaching = sum(db.scalars(select(TeacherAssignment.weekly_hours).where(TeacherAssignment.institution_id==institution_id, TeacherAssignment.teacher_id==teacher_id, TeacherAssignment.academic_year_id==year_id, TeacherAssignment.status==AssignmentStatus.active)).all())
    non_teaching = sum(db.scalars(select(TeacherDuty.weekly_hours).where(TeacherDuty.institution_id==institution_id, TeacherDuty.teacher_id==teacher_id, TeacherDuty.academic_year_id==year_id, TeacherDuty.status==AssignmentStatus.active)).all())
    return teaching, non_teaching

@router.post('/teacher-workload/subjects', response_model=InstitutionalSubjectOut, status_code=201)
def create_subject(p: InstitutionalSubjectCreate, user: User=Depends(get_current_user), db: Session=Depends(get_db)):
    manager(user); item=InstitutionalSubject(institution_id=user.institution_id, **p.model_dump()); db.add(item)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,'El código de asignatura ya existe')
    db.refresh(item); return item

@router.get('/teacher-workload/subjects', response_model=list[InstitutionalSubjectOut])
def list_subjects(user: User=Depends(get_current_user), db: Session=Depends(get_db)):
    return list(db.scalars(select(InstitutionalSubject).where(InstitutionalSubject.institution_id==user.institution_id).order_by(InstitutionalSubject.area,InstitutionalSubject.name)))

@router.post('/teacher-workload/policies', response_model=WorkloadPolicyOut, status_code=201)
def create_workload_policy(p: WorkloadPolicyCreate, user: User=Depends(get_current_user), db: Session=Depends(get_db)):
    manager(user); scoped_academic_year(db,p.academic_year_id,user)
    if p.max_teaching_hours > p.max_weekly_hours: raise HTTPException(422,'Las horas pedagógicas no pueden superar la carga semanal máxima')
    item=WorkloadPolicy(institution_id=user.institution_id,**p.model_dump()); db.add(item)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,'Ya existe una política de carga para el año lectivo')
    db.refresh(item); return item

@router.get('/teacher-workload/policies', response_model=list[WorkloadPolicyOut])
def list_workload_policies(user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    return list(db.scalars(select(WorkloadPolicy).where(WorkloadPolicy.institution_id==user.institution_id)))

@router.post('/teacher-workload/assignments', response_model=TeacherAssignmentOut, status_code=201)
def create_teacher_assignment(p: TeacherAssignmentCreate,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    manager(user); scoped_teacher(db,p.teacher_id,user); year=scoped_academic_year(db,p.academic_year_id,user)
    section=scoped_structure(db,ClassSection,p.class_section_id,user,'Paralelo'); subject=scoped_structure(db,InstitutionalSubject,p.subject_id,user,'Asignatura')
    if section.academic_year_id != year.id: raise HTTPException(422,'El paralelo no pertenece al año lectivo seleccionado')
    policy=workload_policy_for(db,year.id,user)
    teaching,non_teaching=teacher_load(db,p.teacher_id,year.id,user.institution_id)
    if policy and teaching+p.weekly_hours > policy.max_teaching_hours: raise HTTPException(409,'La asignación supera el máximo de horas pedagógicas')
    if policy and teaching+non_teaching+p.weekly_hours > policy.max_weekly_hours: raise HTTPException(409,'La asignación genera sobrecarga semanal')
    item=TeacherAssignment(institution_id=user.institution_id,**p.model_dump()); db.add(item)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,'La asignación docente ya existe')
    db.refresh(item); record_academic_event(db,user,'TeacherAssignment',item.id,'TeacherAssignmentCreated'); db.commit(); return item

@router.get('/teacher-workload/assignments', response_model=list[TeacherAssignmentOut])
def list_teacher_assignments(academic_year_id: str|None=None,teacher_id: str|None=None,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    stmt=select(TeacherAssignment).where(TeacherAssignment.institution_id==user.institution_id)
    if academic_year_id: stmt=stmt.where(TeacherAssignment.academic_year_id==academic_year_id)
    if teacher_id: stmt=stmt.where(TeacherAssignment.teacher_id==teacher_id)
    return list(db.scalars(stmt.order_by(TeacherAssignment.created_at.desc())))

@router.post('/teacher-workload/duties', response_model=TeacherDutyOut, status_code=201)
def create_teacher_duty(p: TeacherDutyCreate,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    manager(user); scoped_teacher(db,p.teacher_id,user); scoped_academic_year(db,p.academic_year_id,user)
    policy=workload_policy_for(db,p.academic_year_id,user); teaching,non_teaching=teacher_load(db,p.teacher_id,p.academic_year_id,user.institution_id)
    if policy and teaching+non_teaching+p.weekly_hours > policy.max_weekly_hours: raise HTTPException(409,'La actividad genera sobrecarga semanal')
    item=TeacherDuty(institution_id=user.institution_id,**p.model_dump()); db.add(item)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,'La actividad docente ya existe')
    db.refresh(item); return item

@router.get('/teacher-workload/duties', response_model=list[TeacherDutyOut])
def list_teacher_duties(academic_year_id: str|None=None,teacher_id: str|None=None,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    stmt=select(TeacherDuty).where(TeacherDuty.institution_id==user.institution_id)
    if academic_year_id: stmt=stmt.where(TeacherDuty.academic_year_id==academic_year_id)
    if teacher_id: stmt=stmt.where(TeacherDuty.teacher_id==teacher_id)
    return list(db.scalars(stmt.order_by(TeacherDuty.created_at.desc())))

@router.get('/teacher-workload/teachers/{teacher_id}', response_model=TeacherWorkloadDetail)
def workload_detail(teacher_id: str,academic_year_id: str,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    teacher=scoped_teacher(db,teacher_id,user); scoped_academic_year(db,academic_year_id,user); policy=workload_policy_for(db,academic_year_id,user)
    teaching,non_teaching=teacher_load(db,teacher.id,academic_year_id,user.institution_id); max_weekly=policy.max_weekly_hours if policy else 40; max_teaching=policy.max_teaching_hours if policy else 30
    return TeacherWorkloadDetail(teacher_id=teacher.id,teacher_name=teacher.full_name,teaching_hours=teaching,non_teaching_hours=non_teaching,total_hours=teaching+non_teaching,max_weekly_hours=max_weekly,max_teaching_hours=max_teaching,overloaded=teaching>max_teaching or teaching+non_teaching>max_weekly)

@router.get('/teacher-workload/summary', response_model=TeacherWorkloadSummary)
def workload_summary(academic_year_id: str|None=None,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    subjects=list(db.scalars(select(InstitutionalSubject).where(InstitutionalSubject.institution_id==user.institution_id)))
    assignments=list(db.scalars(select(TeacherAssignment).where(TeacherAssignment.institution_id==user.institution_id)))
    duties=list(db.scalars(select(TeacherDuty).where(TeacherDuty.institution_id==user.institution_id)))
    if academic_year_id:
        assignments=[x for x in assignments if x.academic_year_id==academic_year_id]; duties=[x for x in duties if x.academic_year_id==academic_year_id]
    teacher_ids={x.teacher_id for x in assignments}|{x.teacher_id for x in duties}; overloaded=0
    for tid in teacher_ids:
        year=academic_year_id or next((x.academic_year_id for x in assignments if x.teacher_id==tid), next((x.academic_year_id for x in duties if x.teacher_id==tid),''))
        if year:
            t,n=teacher_load(db,tid,year,user.institution_id); p=workload_policy_for(db,year,user)
            if p and (t>p.max_teaching_hours or t+n>p.max_weekly_hours): overloaded+=1
    teacher_count=len(list(db.scalars(select(Teacher).where(Teacher.institution_id==user.institution_id))))
    return TeacherWorkloadSummary(teachers=teacher_count,subjects=len(subjects),assignments=len(assignments),duties=len(duties),total_teaching_hours=sum(x.weekly_hours for x in assignments if x.status==AssignmentStatus.active),total_non_teaching_hours=sum(x.weekly_hours for x in duties if x.status==AssignmentStatus.active),overloaded_teachers=overloaded)

@router.post('/scheduling/time-blocks', response_model=TimeBlockOut, status_code=201)
def create_time_block(p: TimeBlockCreate, user: User=Depends(get_current_user), db: Session=Depends(get_db)):
    manager(user)
    year=db.scalar(select(AcademicYear).where(AcademicYear.id==p.academic_year_id,AcademicYear.institution_id==user.institution_id))
    shift=db.scalar(select(AcademicShift).where(AcademicShift.id==p.shift_id,AcademicShift.institution_id==user.institution_id))
    if not year or not shift: raise HTTPException(404,'Año lectivo o jornada no encontrados')
    if p.end_time <= p.start_time: raise HTTPException(422,'La hora final debe ser posterior a la inicial')
    item=TimeBlock(institution_id=user.institution_id,**p.model_dump()); db.add(item)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,'El bloque ya existe para ese día y secuencia')
    db.refresh(item); return item

@router.get('/scheduling/time-blocks', response_model=list[TimeBlockOut])
def list_time_blocks(academic_year_id: str|None=None,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    q=select(TimeBlock).where(TimeBlock.institution_id==user.institution_id)
    if academic_year_id: q=q.where(TimeBlock.academic_year_id==academic_year_id)
    return list(db.scalars(q.order_by(TimeBlock.weekday,TimeBlock.sequence)))

@router.post('/scheduling/availability', response_model=TeacherAvailabilityOut, status_code=201)
def create_availability(p: TeacherAvailabilityCreate,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    manager(user)
    teacher=db.scalar(select(Teacher).where(Teacher.id==p.teacher_id,Teacher.institution_id==user.institution_id))
    block=db.scalar(select(TimeBlock).where(TimeBlock.id==p.time_block_id,TimeBlock.institution_id==user.institution_id))
    if not teacher or not block or block.academic_year_id!=p.academic_year_id: raise HTTPException(404,'Docente o bloque no válido')
    item=TeacherAvailability(institution_id=user.institution_id,**p.model_dump()); db.add(item)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,'La disponibilidad ya fue registrada')
    db.refresh(item); return item

@router.get('/scheduling/availability', response_model=list[TeacherAvailabilityOut])
def list_availability(academic_year_id: str|None=None,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    q=select(TeacherAvailability).where(TeacherAvailability.institution_id==user.institution_id)
    if academic_year_id: q=q.where(TeacherAvailability.academic_year_id==academic_year_id)
    return list(db.scalars(q))

@router.post('/scheduling/generate', response_model=ScheduleVersionOut, status_code=201)
def generate_schedule_version(p: ScheduleGenerateRequest,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    manager(user)
    year=db.scalar(select(AcademicYear).where(AcademicYear.id==p.academic_year_id,AcademicYear.institution_id==user.institution_id))
    if not year: raise HTTPException(404,'Año lectivo no encontrado')
    current=db.scalar(select(ScheduleVersion.version_number).where(ScheduleVersion.institution_id==user.institution_id,ScheduleVersion.academic_year_id==p.academic_year_id).order_by(ScheduleVersion.version_number.desc()).limit(1)) or 0
    version=ScheduleVersion(institution_id=user.institution_id,academic_year_id=p.academic_year_id,name=p.name,version_number=current+1,status=ScheduleStatus.generated,generated_by='greedy-v1',created_by_user_id=user.id)
    db.add(version); db.flush(); generate_schedule(db,version,user.institution_id); db.commit(); db.refresh(version); return version

@router.get('/scheduling/versions', response_model=list[ScheduleVersionOut])
def list_schedule_versions(academic_year_id: str|None=None,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    q=select(ScheduleVersion).where(ScheduleVersion.institution_id==user.institution_id)
    if academic_year_id: q=q.where(ScheduleVersion.academic_year_id==academic_year_id)
    return list(db.scalars(q.order_by(ScheduleVersion.created_at.desc())))

@router.get('/scheduling/versions/{version_id}/lessons', response_model=list[ScheduledLessonOut])
def list_scheduled_lessons(version_id: str,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    version=db.scalar(select(ScheduleVersion).where(ScheduleVersion.id==version_id,ScheduleVersion.institution_id==user.institution_id))
    if not version: raise HTTPException(404,'Versión de horario no encontrada')
    return list(db.scalars(select(ScheduledLesson).where(ScheduledLesson.schedule_version_id==version_id,ScheduledLesson.institution_id==user.institution_id)))

@router.post('/scheduling/versions/{version_id}/transition', response_model=ScheduleVersionOut)
def transition_schedule(version_id: str,p: ScheduleTransition,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    manager(user); item=db.scalar(select(ScheduleVersion).where(ScheduleVersion.id==version_id,ScheduleVersion.institution_id==user.institution_id))
    if not item: raise HTTPException(404,'Versión de horario no encontrada')
    allowed={ScheduleStatus.draft:{ScheduleStatus.generated,ScheduleStatus.archived},ScheduleStatus.generated:{ScheduleStatus.published,ScheduleStatus.archived},ScheduleStatus.published:{ScheduleStatus.archived},ScheduleStatus.archived:set()}
    if p.to_status not in allowed[item.status]: raise HTTPException(409,'Transición de horario no permitida')
    if p.to_status==ScheduleStatus.published:
        for other in db.scalars(select(ScheduleVersion).where(ScheduleVersion.institution_id==user.institution_id,ScheduleVersion.academic_year_id==item.academic_year_id,ScheduleVersion.status==ScheduleStatus.published,ScheduleVersion.id!=item.id)):
            other.status=ScheduleStatus.archived
        item.published_at=datetime.utcnow()
    item.status=p.to_status; db.commit(); db.refresh(item); return item

@router.get('/scheduling/summary', response_model=ScheduleSummary)
def scheduling_summary(academic_year_id: str|None=None,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    def count(model):
        q=select(model).where(model.institution_id==user.institution_id)
        if academic_year_id and hasattr(model,'academic_year_id'): q=q.where(model.academic_year_id==academic_year_id)
        return len(list(db.scalars(q)))
    versions=list(db.scalars(select(ScheduleVersion).where(ScheduleVersion.institution_id==user.institution_id)))
    if academic_year_id: versions=[v for v in versions if v.academic_year_id==academic_year_id]
    return ScheduleSummary(time_blocks=count(TimeBlock),availability_rules=count(TeacherAvailability),versions=len(versions),published_versions=sum(v.status==ScheduleStatus.published for v in versions),scheduled_lessons=count(ScheduledLesson),unscheduled_hours=sum(v.conflicts_count for v in versions if v.status!=ScheduleStatus.archived))

# Attendance Engine Domain v1.1
@router.post('/attendance-engine/enrollments', response_model=SectionEnrollmentOut, status_code=201)
def create_section_enrollment(p: SectionEnrollmentCreate,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    manager(user)
    student=db.scalar(select(Student).where(Student.id==p.student_id,Student.institution_id==user.institution_id))
    section=db.scalar(select(ClassSection).where(ClassSection.id==p.class_section_id,ClassSection.institution_id==user.institution_id))
    year=db.scalar(select(AcademicYear).where(AcademicYear.id==p.academic_year_id,AcademicYear.institution_id==user.institution_id))
    if not student or not section or not year or section.academic_year_id!=year.id: raise HTTPException(404,'Estudiante, paralelo o año lectivo no válidos')
    count=len(list(db.scalars(select(SectionEnrollment.id).where(SectionEnrollment.class_section_id==section.id,SectionEnrollment.status==EnrollmentStatus.active))))
    if count>=section.capacity: raise HTTPException(409,'El paralelo alcanzó su capacidad máxima')
    item=SectionEnrollment(institution_id=user.institution_id,**p.model_dump()); db.add(item)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,'El estudiante ya está matriculado en este paralelo')
    db.refresh(item); return item

@router.get('/attendance-engine/enrollments', response_model=list[SectionEnrollmentOut])
def list_section_enrollments(class_section_id: str|None=None,student_id: str|None=None,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    q=select(SectionEnrollment).where(SectionEnrollment.institution_id==user.institution_id)
    if class_section_id: q=q.where(SectionEnrollment.class_section_id==class_section_id)
    if student_id: q=q.where(SectionEnrollment.student_id==student_id)
    return list(db.scalars(q.order_by(SectionEnrollment.enrolled_at.desc())))

@router.post('/attendance-engine/sessions', response_model=AttendanceEngineSessionOut, status_code=201)
def open_attendance_session(p: AttendanceEngineSessionCreate,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    lesson=db.scalar(select(ScheduledLesson).where(ScheduledLesson.id==p.scheduled_lesson_id,ScheduledLesson.institution_id==user.institution_id))
    if not lesson: raise HTTPException(404,'Clase programada no encontrada')
    version=db.scalar(select(ScheduleVersion).where(ScheduleVersion.id==lesson.schedule_version_id,ScheduleVersion.institution_id==user.institution_id,ScheduleVersion.status==ScheduleStatus.published))
    if not version: raise HTTPException(409,'La asistencia solo puede abrirse desde un horario publicado')
    item=ClassAttendanceSession(institution_id=user.institution_id,academic_year_id=version.academic_year_id,scheduled_lesson_id=lesson.id,class_section_id=lesson.class_section_id,subject_id=lesson.subject_id,teacher_id=lesson.teacher_id,time_block_id=lesson.time_block_id,session_date=p.session_date,notes=p.notes,opened_by_user_id=user.id)
    db.add(item)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,'La sesión de asistencia ya existe para esta clase y fecha')
    db.refresh(item); return item

@router.get('/attendance-engine/sessions', response_model=list[AttendanceEngineSessionOut])
def list_attendance_engine_sessions(academic_year_id: str|None=None,class_section_id: str|None=None,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    q=select(ClassAttendanceSession).where(ClassAttendanceSession.institution_id==user.institution_id)
    if academic_year_id: q=q.where(ClassAttendanceSession.academic_year_id==academic_year_id)
    if class_section_id: q=q.where(ClassAttendanceSession.class_section_id==class_section_id)
    return list(db.scalars(q.order_by(ClassAttendanceSession.session_date.desc())))

@router.put('/attendance-engine/sessions/{session_id}/records', response_model=list[AttendanceEngineRecordOut])
def upsert_attendance_engine_records(session_id: str,p: AttendanceEngineBulkUpsert,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    session=db.scalar(select(ClassAttendanceSession).where(ClassAttendanceSession.id==session_id,ClassAttendanceSession.institution_id==user.institution_id))
    if not session: raise HTTPException(404,'Sesión de asistencia no encontrada')
    if session.status!=AttendanceSessionStatus.open: raise HTTPException(409,'La sesión está cerrada')
    enrolled={x.student_id for x in db.scalars(select(SectionEnrollment).where(SectionEnrollment.class_section_id==session.class_section_id,SectionEnrollment.status==EnrollmentStatus.active))}
    out=[]
    for row in p.records:
        if row.student_id not in enrolled: raise HTTPException(409,'El estudiante no pertenece al paralelo')
        rec=db.scalar(select(ClassAttendanceRecord).where(ClassAttendanceRecord.session_id==session.id,ClassAttendanceRecord.student_id==row.student_id))
        if not rec:
            rec=ClassAttendanceRecord(institution_id=user.institution_id,session_id=session.id,student_id=row.student_id,recorded_by_user_id=user.id)
            db.add(rec)
        rec.status=row.status; rec.minutes_late=row.minutes_late; rec.observation=row.observation; rec.recorded_by_user_id=user.id; rec.recorded_at=datetime.utcnow(); out.append(rec)
    db.commit()
    for r in out: db.refresh(r)
    return out

@router.get('/attendance-engine/sessions/{session_id}/records', response_model=list[AttendanceEngineRecordOut])
def list_attendance_engine_records(session_id: str,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    session=db.scalar(select(ClassAttendanceSession).where(ClassAttendanceSession.id==session_id,ClassAttendanceSession.institution_id==user.institution_id))
    if not session: raise HTTPException(404,'Sesión no encontrada')
    return list(db.scalars(select(ClassAttendanceRecord).where(ClassAttendanceRecord.session_id==session.id)))

@router.post('/attendance-engine/sessions/{session_id}/close', response_model=AttendanceEngineSessionOut)
def close_attendance_engine_session(session_id: str,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    item=db.scalar(select(ClassAttendanceSession).where(ClassAttendanceSession.id==session_id,ClassAttendanceSession.institution_id==user.institution_id))
    if not item: raise HTTPException(404,'Sesión no encontrada')
    if item.status!=AttendanceSessionStatus.open: raise HTTPException(409,'La sesión ya fue cerrada')
    enrolled=len(list(db.scalars(select(SectionEnrollment.id).where(SectionEnrollment.class_section_id==item.class_section_id,SectionEnrollment.status==EnrollmentStatus.active))))
    records=len(list(db.scalars(select(ClassAttendanceRecord.id).where(ClassAttendanceRecord.session_id==item.id))))
    if records<enrolled: raise HTTPException(409,'Debe registrar asistencia para toda la nómina antes de cerrar')
    item.status=AttendanceSessionStatus.closed; item.closed_at=datetime.utcnow(); db.commit(); db.refresh(item); return item

@router.post('/attendance-engine/justifications', response_model=AttendanceJustificationOut, status_code=201)
def create_attendance_justification(p: AttendanceJustificationCreate,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    record=db.scalar(select(ClassAttendanceRecord).where(ClassAttendanceRecord.id==p.attendance_record_id,ClassAttendanceRecord.institution_id==user.institution_id))
    if not record: raise HTTPException(404,'Registro de asistencia no encontrado')
    item=AttendanceJustification(institution_id=user.institution_id,requested_by_user_id=user.id,**p.model_dump()); db.add(item)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,'El registro ya tiene una justificación')
    db.refresh(item); return item

@router.post('/attendance-engine/justifications/{justification_id}/review', response_model=AttendanceJustificationOut)
def review_attendance_justification(justification_id: str,p: AttendanceJustificationReview,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    manager(user); item=db.scalar(select(AttendanceJustification).where(AttendanceJustification.id==justification_id,AttendanceJustification.institution_id==user.institution_id))
    if not item: raise HTTPException(404,'Justificación no encontrada')
    if p.status not in {JustificationStatus.approved,JustificationStatus.rejected}: raise HTTPException(422,'Estado de revisión no válido')
    item.status=p.status; item.reviewed_by_user_id=user.id; item.reviewed_at=datetime.utcnow()
    if p.status==JustificationStatus.approved:
        record=db.get(ClassAttendanceRecord,item.attendance_record_id); record.status=AttendanceStatus.excused
    db.commit(); db.refresh(item); return item

@router.get('/attendance-engine/students/{student_id}/summary', response_model=AttendanceStudentSummary)
def attendance_student_summary(student_id: str,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    if not db.scalar(select(Student.id).where(Student.id==student_id,Student.institution_id==user.institution_id)): raise HTTPException(404,'Estudiante no encontrado')
    return student_summary(db,user.institution_id,student_id)

@router.post('/attendance-engine/alerts/recalculate', response_model=list[AttendanceAlertOut])
def recalculate_attendance_alerts(academic_year_id: str,threshold: int=80,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    manager(user); results=[]
    ids={x.student_id for x in db.scalars(select(SectionEnrollment).where(SectionEnrollment.institution_id==user.institution_id,SectionEnrollment.academic_year_id==academic_year_id,SectionEnrollment.status==EnrollmentStatus.active))}
    for sid in ids:
        summary=student_summary(db,user.institution_id,sid)
        existing=db.scalar(select(AttendanceAlert).where(AttendanceAlert.institution_id==user.institution_id,AttendanceAlert.academic_year_id==academic_year_id,AttendanceAlert.student_id==sid,AttendanceAlert.alert_type=='low_attendance'))
        if summary['attendance_rate']<threshold:
            severity=AlertSeverity.critical if summary['attendance_rate']<60 else AlertSeverity.high if summary['attendance_rate']<70 else AlertSeverity.medium
            if not existing:
                existing=AttendanceAlert(institution_id=user.institution_id,academic_year_id=academic_year_id,student_id=sid,alert_type='low_attendance')
                db.add(existing)
            existing.severity=severity; existing.attendance_rate=summary['attendance_rate']; existing.message=f"Asistencia del {summary['attendance_rate']}%, inferior al umbral institucional de {threshold}%"; existing.is_resolved=False; results.append(existing)
        elif existing: existing.is_resolved=True
    db.commit()
    for x in results: db.refresh(x)
    return results

@router.get('/attendance-engine/alerts', response_model=list[AttendanceAlertOut])
def list_attendance_alerts(active_only: bool=True,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    q=select(AttendanceAlert).where(AttendanceAlert.institution_id==user.institution_id)
    if active_only: q=q.where(AttendanceAlert.is_resolved==False)
    return list(db.scalars(q.order_by(AttendanceAlert.created_at.desc())))

@router.get('/attendance-engine/sessions/{session_id}/export.xlsx')
def export_attendance_xlsx(session_id: str,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    if not db.scalar(select(ClassAttendanceSession.id).where(ClassAttendanceSession.id==session_id,ClassAttendanceSession.institution_id==user.institution_id)): raise HTTPException(404,'Sesión no encontrada')
    return StreamingResponse(BytesIO(attendance_xlsx(db,user.institution_id,session_id)),media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':'attachment; filename=asistencia.xlsx'})

@router.get('/attendance-engine/sessions/{session_id}/export.pdf')
def export_attendance_pdf(session_id: str,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    if not db.scalar(select(ClassAttendanceSession.id).where(ClassAttendanceSession.id==session_id,ClassAttendanceSession.institution_id==user.institution_id)): raise HTTPException(404,'Sesión no encontrada')
    return StreamingResponse(BytesIO(attendance_pdf(db,user.institution_id,session_id)),media_type='application/pdf',headers={'Content-Disposition':'attachment; filename=asistencia.pdf'})

@router.get('/attendance-engine/summary', response_model=AttendanceEngineSummary)
def attendance_engine_summary(user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    def count(model): return len(list(db.scalars(select(model.id).where(model.institution_id==user.institution_id))))
    records=list(db.scalars(select(ClassAttendanceRecord).where(ClassAttendanceRecord.institution_id==user.institution_id)))
    attended=sum(x.status in {AttendanceStatus.present,AttendanceStatus.late,AttendanceStatus.excused} for x in records)
    return AttendanceEngineSummary(section_enrollments=count(SectionEnrollment),sessions=count(ClassAttendanceSession),records=len(records),open_sessions=len(list(db.scalars(select(ClassAttendanceSession.id).where(ClassAttendanceSession.institution_id==user.institution_id,ClassAttendanceSession.status==AttendanceSessionStatus.open)))),pending_justifications=len(list(db.scalars(select(AttendanceJustification.id).where(AttendanceJustification.institution_id==user.institution_id,AttendanceJustification.status==JustificationStatus.pending)))),active_alerts=len(list(db.scalars(select(AttendanceAlert.id).where(AttendanceAlert.institution_id==user.institution_id,AttendanceAlert.is_resolved==False)))),attendance_rate=round(attended*100/len(records)) if records else 100)

# Gradebook & Assessment Engine Domain

def scoped_gradebook_category(db: Session, category_id: str, user: User) -> GradebookCategory:
    item = db.scalar(select(GradebookCategory).where(GradebookCategory.id == category_id, GradebookCategory.institution_id == user.institution_id))
    if not item: raise HTTPException(404, 'Categoría de calificación no encontrada')
    return item

def scoped_assessment_activity(db: Session, activity_id: str, user: User) -> AssessmentActivity:
    item = db.scalar(select(AssessmentActivity).where(AssessmentActivity.id == activity_id, AssessmentActivity.institution_id == user.institution_id))
    if not item: raise HTTPException(404, 'Actividad evaluativa no encontrada')
    return item

@router.post('/gradebook/categories', response_model=GradebookCategoryOut, status_code=201)
def create_gradebook_category(p: GradebookCategoryCreate, user: User=Depends(get_current_user), db: Session=Depends(get_db)):
    manager(user)
    year=db.scalar(select(AcademicYear).where(AcademicYear.id==p.academic_year_id, AcademicYear.institution_id==user.institution_id))
    section=db.scalar(select(ClassSection).where(ClassSection.id==p.class_section_id, ClassSection.institution_id==user.institution_id))
    subject=db.scalar(select(InstitutionalSubject).where(InstitutionalSubject.id==p.subject_id, InstitutionalSubject.institution_id==user.institution_id))
    if not year or not section or not subject: raise HTTPException(404,'Año lectivo, paralelo o asignatura no encontrados')
    if p.academic_stage_id:
        stage=db.scalar(select(AcademicStage).where(AcademicStage.id==p.academic_stage_id,AcademicStage.institution_id==user.institution_id))
        if not stage: raise HTTPException(404,'Etapa académica no encontrada')
    current=sum(float(x.weight) for x in db.scalars(select(GradebookCategory).where(GradebookCategory.institution_id==user.institution_id,GradebookCategory.academic_year_id==p.academic_year_id,GradebookCategory.academic_stage_id==p.academic_stage_id,GradebookCategory.class_section_id==p.class_section_id,GradebookCategory.subject_id==p.subject_id)))
    if current+p.weight>100.0001: raise HTTPException(409,'La suma de ponderaciones supera el 100 %')
    item=GradebookCategory(institution_id=user.institution_id,**p.model_dump()); db.add(item)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,'La categoría ya existe')
    db.refresh(item); return item

@router.get('/gradebook/categories', response_model=list[GradebookCategoryOut])
def list_gradebook_categories(academic_year_id: str|None=None,class_section_id: str|None=None,subject_id: str|None=None,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    q=select(GradebookCategory).where(GradebookCategory.institution_id==user.institution_id)
    if academic_year_id:q=q.where(GradebookCategory.academic_year_id==academic_year_id)
    if class_section_id:q=q.where(GradebookCategory.class_section_id==class_section_id)
    if subject_id:q=q.where(GradebookCategory.subject_id==subject_id)
    return list(db.scalars(q.order_by(GradebookCategory.created_at)))

@router.post('/gradebook/activities', response_model=AssessmentActivityOut, status_code=201)
def create_assessment_activity(p: AssessmentActivityCreate,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    category=scoped_gradebook_category(db,p.gradebook_category_id,user)
    assignment=db.scalar(select(TeacherAssignment).where(TeacherAssignment.id==p.teacher_assignment_id,TeacherAssignment.institution_id==user.institution_id))
    if not assignment or assignment.class_section_id!=category.class_section_id or assignment.subject_id!=category.subject_id: raise HTTPException(409,'La asignación docente no corresponde al libro de calificaciones')
    if p.maximum_score>category.maximum_score: raise HTTPException(422,'La escala de la actividad supera la escala de la categoría')
    item=AssessmentActivity(institution_id=user.institution_id,created_by_user_id=user.id,**p.model_dump()); db.add(item)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,'La actividad ya existe en la categoría')
    db.refresh(item); return item

@router.get('/gradebook/activities', response_model=list[AssessmentActivityOut])
def list_assessment_activities(gradebook_category_id: str|None=None,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    q=select(AssessmentActivity).where(AssessmentActivity.institution_id==user.institution_id)
    if gradebook_category_id:q=q.where(AssessmentActivity.gradebook_category_id==gradebook_category_id)
    return list(db.scalars(q.order_by(AssessmentActivity.activity_date.desc())))

@router.post('/gradebook/activities/{activity_id}/transition', response_model=AssessmentActivityOut)
def transition_assessment_activity(activity_id: str,p: AssessmentActivityTransition,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    item=scoped_assessment_activity(db,activity_id,user)
    allowed={AssessmentStatus.draft:{AssessmentStatus.published,AssessmentStatus.archived},AssessmentStatus.published:{AssessmentStatus.closed,AssessmentStatus.archived},AssessmentStatus.closed:{AssessmentStatus.archived},AssessmentStatus.archived:set()}
    if p.to_status not in allowed[item.status]: raise HTTPException(409,'Transición de actividad no permitida')
    if p.to_status==AssessmentStatus.published:
        enrolled=db.scalar(select(SectionEnrollment.id).where(SectionEnrollment.institution_id==user.institution_id,SectionEnrollment.class_section_id==db.get(TeacherAssignment,item.teacher_assignment_id).class_section_id,SectionEnrollment.status==EnrollmentStatus.active).limit(1))
        if not enrolled: raise HTTPException(409,'No existen estudiantes matriculados en el paralelo')
    item.status=p.to_status; db.commit(); db.refresh(item); return item

@router.put('/gradebook/activities/{activity_id}/scores', response_model=list[AssessmentScoreOut])
def upsert_assessment_scores(activity_id: str,p: AssessmentScoreBulkUpsert,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    item=scoped_assessment_activity(db,activity_id,user)
    if item.status==AssessmentStatus.archived: raise HTTPException(409,'La actividad está archivada')
    assignment=db.get(TeacherAssignment,item.teacher_assignment_id)
    output=[]
    for row in p.scores:
        enrolled=db.scalar(select(SectionEnrollment.id).where(SectionEnrollment.institution_id==user.institution_id,SectionEnrollment.class_section_id==assignment.class_section_id,SectionEnrollment.student_id==row.student_id,SectionEnrollment.status==EnrollmentStatus.active))
        if not enrolled: raise HTTPException(409,f'El estudiante {row.student_id} no está matriculado en el paralelo')
        if row.score>item.maximum_score: raise HTTPException(422,f'La nota supera la escala máxima de {item.maximum_score}')
        score=db.scalar(select(AssessmentScore).where(AssessmentScore.assessment_activity_id==item.id,AssessmentScore.student_id==row.student_id))
        if score:
            score.score=row.score;score.observation=row.observation;score.is_recovery=row.is_recovery;score.recorded_by_user_id=user.id;score.recorded_at=datetime.utcnow()
        else:
            score=AssessmentScore(institution_id=user.institution_id,assessment_activity_id=item.id,recorded_by_user_id=user.id,**row.model_dump());db.add(score)
        output.append(score)
    db.commit()
    for score in output: db.refresh(score)
    return output

@router.get('/gradebook/activities/{activity_id}/scores', response_model=list[AssessmentScoreOut])
def list_assessment_scores(activity_id: str,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    scoped_assessment_activity(db,activity_id,user)
    return list(db.scalars(select(AssessmentScore).where(AssessmentScore.institution_id==user.institution_id,AssessmentScore.assessment_activity_id==activity_id).order_by(AssessmentScore.student_id)))

@router.get('/gradebook/students/{student_id}/summary', response_model=StudentGradebookSummary)
def gradebook_student_summary(student_id: str,class_section_id: str|None=None,subject_id: str|None=None,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    student=db.scalar(select(Student).where(Student.id==student_id,Student.institution_id==user.institution_id))
    if not student:raise HTTPException(404,'Estudiante no encontrado')
    return student_grade_summary(db,user.institution_id,student_id,class_section_id,subject_id)

@router.post('/gradebook/alerts/recalculate', response_model=list[PerformanceAlertOut])
def recalculate_performance_alerts(academic_year_id: str,class_section_id: str,subject_id: str,threshold: float=7,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    enrollments=list(db.scalars(select(SectionEnrollment).where(SectionEnrollment.institution_id==user.institution_id,SectionEnrollment.academic_year_id==academic_year_id,SectionEnrollment.class_section_id==class_section_id,SectionEnrollment.status==EnrollmentStatus.active)))
    result=[]
    for enrollment in enrollments:
        summary=student_grade_summary(db,user.institution_id,enrollment.student_id,class_section_id,subject_id)
        alert=db.scalar(select(PerformanceAlert).where(PerformanceAlert.institution_id==user.institution_id,PerformanceAlert.academic_year_id==academic_year_id,PerformanceAlert.student_id==enrollment.student_id,PerformanceAlert.class_section_id==class_section_id,PerformanceAlert.subject_id==subject_id,PerformanceAlert.alert_type=='low_performance'))
        low=summary['activities']>0 and summary['normalized_average']<threshold
        if low:
            severity=AlertSeverity.critical if summary['normalized_average']<4 else AlertSeverity.high if summary['normalized_average']<6 else AlertSeverity.medium
            if not alert:
                alert=PerformanceAlert(institution_id=user.institution_id,academic_year_id=academic_year_id,student_id=enrollment.student_id,class_section_id=class_section_id,subject_id=subject_id,severity=severity,average_score=summary['normalized_average'],message=f"Promedio {summary['normalized_average']}/10 inferior al umbral {threshold}");db.add(alert)
            else:
                alert.severity=severity;alert.average_score=summary['normalized_average'];alert.message=f"Promedio {summary['normalized_average']}/10 inferior al umbral {threshold}";alert.is_resolved=False
            result.append(alert)
        elif alert: alert.is_resolved=True
    db.commit()
    for alert in result: db.refresh(alert)
    return result

@router.get('/gradebook/alerts', response_model=list[PerformanceAlertOut])
def list_performance_alerts(active_only: bool=True,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    q=select(PerformanceAlert).where(PerformanceAlert.institution_id==user.institution_id)
    if active_only:q=q.where(PerformanceAlert.is_resolved==False)
    return list(db.scalars(q.order_by(PerformanceAlert.created_at.desc())))

@router.get('/gradebook/export.xlsx')
def export_gradebook_xlsx(class_section_id: str,subject_id: str,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    return StreamingResponse(BytesIO(gradebook_xlsx(db,user.institution_id,class_section_id,subject_id)),media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':'attachment; filename=libro-calificaciones.xlsx'})

@router.get('/gradebook/export.pdf')
def export_gradebook_pdf(class_section_id: str,subject_id: str,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    return StreamingResponse(BytesIO(gradebook_pdf(db,user.institution_id,class_section_id,subject_id)),media_type='application/pdf',headers={'Content-Disposition':'attachment; filename=libro-calificaciones.pdf'})

@router.get('/gradebook/summary', response_model=GradebookSummary)
def gradebook_summary(user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    categories=list(db.scalars(select(GradebookCategory).where(GradebookCategory.institution_id==user.institution_id)))
    activities=list(db.scalars(select(AssessmentActivity).where(AssessmentActivity.institution_id==user.institution_id)))
    scores=list(db.scalars(select(AssessmentScore).where(AssessmentScore.institution_id==user.institution_id)))
    alerts=list(db.scalars(select(PerformanceAlert).where(PerformanceAlert.institution_id==user.institution_id,PerformanceAlert.is_resolved==False)))
    normalized=[(s.score/db.get(AssessmentActivity,s.assessment_activity_id).maximum_score)*10 for s in scores if db.get(AssessmentActivity,s.assessment_activity_id).maximum_score]
    return GradebookSummary(categories=len(categories),activities=len(activities),scores=len(scores),published_activities=sum(1 for a in activities if a.status==AssessmentStatus.published),active_alerts=len(alerts),institutional_average=round(sum(normalized)/len(normalized),2) if normalized else 0.0)


def scoped_progression_policy(db: Session, policy_id: str, user: User) -> ProgressionPolicy:
    item=db.scalar(select(ProgressionPolicy).where(ProgressionPolicy.id==policy_id,ProgressionPolicy.institution_id==user.institution_id))
    if not item: raise HTTPException(404,'Política de promoción no encontrada')
    return item

@router.post('/progression/policies', response_model=ProgressionPolicyOut, status_code=201)
def create_progression_policy(p: ProgressionPolicyCreate,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    manager(user)
    if p.recovery_score > p.passing_score: raise HTTPException(422,'La nota de recuperación no puede superar la nota mínima de aprobación')
    existing=db.scalar(select(ProgressionPolicy).where(ProgressionPolicy.institution_id==user.institution_id,ProgressionPolicy.academic_year_id==p.academic_year_id))
    if existing:
        for k,v in p.model_dump().items(): setattr(existing,k,v)
        db.commit(); db.refresh(existing); return existing
    item=ProgressionPolicy(institution_id=user.institution_id,**p.model_dump()); db.add(item); db.commit(); db.refresh(item); return item

@router.get('/progression/policies', response_model=list[ProgressionPolicyOut])
def list_progression_policies(academic_year_id: str|None=None,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    q=select(ProgressionPolicy).where(ProgressionPolicy.institution_id==user.institution_id)
    if academic_year_id:q=q.where(ProgressionPolicy.academic_year_id==academic_year_id)
    return list(db.scalars(q.order_by(ProgressionPolicy.created_at.desc())))

@router.post('/progression/calculate', response_model=list[ProgressionRecordOut])
def calculate_progression_records(p: ProgressionCalculateRequest,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    manager(user)
    try:return calculate_progression(db,user.institution_id,user.id,p.academic_year_id,p.class_section_id)
    except ValueError as exc: raise HTTPException(422,str(exc))

@router.get('/progression/records', response_model=list[ProgressionRecordOut])
def list_progression_records(academic_year_id: str|None=None,class_section_id: str|None=None,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    q=select(AcademicProgressionRecord).where(AcademicProgressionRecord.institution_id==user.institution_id)
    if academic_year_id:q=q.where(AcademicProgressionRecord.academic_year_id==academic_year_id)
    if class_section_id:q=q.where(AcademicProgressionRecord.class_section_id==class_section_id)
    return list(db.scalars(q.order_by(AcademicProgressionRecord.calculated_at.desc())))

@router.post('/progression/records/{record_id}/transition', response_model=ProgressionRecordOut)
def transition_progression_record(record_id: str,p: ProgressionTransition,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    manager(user)
    record=db.scalar(select(AcademicProgressionRecord).where(AcademicProgressionRecord.id==record_id,AcademicProgressionRecord.institution_id==user.institution_id))
    if not record: raise HTTPException(404,'Registro de promoción no encontrado')
    allowed={ProgressionStatus.calculated:{ProgressionStatus.approved},ProgressionStatus.approved:{ProgressionStatus.published},ProgressionStatus.published:{ProgressionStatus.archived}}
    if p.to_status not in allowed.get(record.status,set()): raise HTTPException(409,'Transición no permitida')
    record.status=p.to_status; record.observations=p.observations
    if p.to_status==ProgressionStatus.approved:
        record.approved_by_user_id=user.id; record.approved_at=datetime.utcnow()
    if p.to_status==ProgressionStatus.published:
        db.add(AcademicHistoryEntry(institution_id=user.institution_id,student_id=record.student_id,academic_year_id=record.academic_year_id,class_section_id=record.class_section_id,description=f'Decisión académica publicada: {record.decision.value}',final_average=record.final_average,attendance_rate=record.attendance_rate,decision=record.decision))
    db.commit(); db.refresh(record); return record

@router.get('/progression/history/{student_id}')
def student_academic_history(student_id: str,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    return list(db.scalars(select(AcademicHistoryEntry).where(AcademicHistoryEntry.institution_id==user.institution_id,AcademicHistoryEntry.student_id==student_id).order_by(AcademicHistoryEntry.created_at.desc())))

@router.get('/progression/export.xlsx')
def export_progression_xlsx(academic_year_id: str,class_section_id: str,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    return StreamingResponse(BytesIO(progression_xlsx(db,user.institution_id,academic_year_id,class_section_id)),media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':'attachment; filename=acta-promocion.xlsx'})

@router.get('/progression/export.pdf')
def export_progression_pdf(academic_year_id: str,class_section_id: str,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    return StreamingResponse(BytesIO(progression_pdf(db,user.institution_id,academic_year_id,class_section_id)),media_type='application/pdf',headers={'Content-Disposition':'attachment; filename=acta-promocion.pdf'})

@router.get('/progression/summary', response_model=ProgressionSummary)
def progression_summary(user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    records=list(db.scalars(select(AcademicProgressionRecord).where(AcademicProgressionRecord.institution_id==user.institution_id)))
    counts={d.value:sum(1 for r in records if r.decision==d) for d in ProgressionDecision}
    decided=sum(counts[k] for k in ('promoted','graduated','retained','recovery','supplementary'))
    return {'records':len(records),'promoted':counts['promoted'],'recovery':counts['recovery'],'supplementary':counts['supplementary'],'retained':counts['retained'],'graduated':counts['graduated'],'published':sum(1 for r in records if r.status==ProgressionStatus.published),'promotion_rate':round(((counts['promoted']+counts['graduated'])/decided*100),2) if decided else 0.0}


# --- Advanced institutional workflow v1.7 ---
@router.post('/workflow/plannings/{planning_id}/rounds', response_model=WorkflowRoundOut, status_code=201)
def create_review_round(planning_id: str, p: WorkflowRoundCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user); planning=scoped_planning(db, planning_id, user)
    reviewer=db.scalar(select(User).where(User.id==p.reviewer_user_id, User.institution_id==user.institution_id, User.is_active==True))
    if not reviewer: raise HTTPException(404, 'Revisor no encontrado')
    current=db.scalar(select(PlanningReviewRound.round_number).where(PlanningReviewRound.planning_id==planning.id).order_by(PlanningReviewRound.round_number.desc()).limit(1)) or 0
    item=PlanningReviewRound(planning_id=planning.id, round_number=current+1, reviewer_user_id=reviewer.id, assigned_by_user_id=user.id, due_at=p.due_at, status=WorkflowRoundStatus.in_review, started_at=datetime.utcnow())
    if planning.status == PlanningStatus.draft: planning.status=PlanningStatus.review
    db.add(item); db.commit(); db.refresh(item); return item

@router.get('/workflow/plannings/{planning_id}/rounds', response_model=list[WorkflowRoundOut])
def list_review_rounds(planning_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scoped_planning(db, planning_id, user)
    return list(db.scalars(select(PlanningReviewRound).where(PlanningReviewRound.planning_id==planning_id).order_by(PlanningReviewRound.round_number.desc())))

@router.post('/workflow/rounds/{round_id}/observations', response_model=WorkflowObservationOut, status_code=201)
def add_workflow_observation(round_id: str, p: WorkflowObservationCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    round_item=db.scalar(select(PlanningReviewRound).join(Planning).join(Teacher).where(PlanningReviewRound.id==round_id, Teacher.institution_id==user.institution_id))
    if not round_item: raise HTTPException(404, 'Ronda no encontrada')
    if user.id != round_item.reviewer_user_id and user.role not in MANAGER_ROLES: raise HTTPException(403, 'Solo el revisor asignado puede observar')
    version=db.scalar(select(PlanningVersion).where(PlanningVersion.planning_id==round_item.planning_id).order_by(PlanningVersion.version_number.desc()).limit(1))
    try: priority=WorkflowPriority(p.priority)
    except ValueError: raise HTTPException(422, 'Prioridad inválida')
    item=PlanningWorkflowObservation(review_round_id=round_id, planning_version_id=version.id if version else None, author_user_id=user.id, category=p.category, priority=priority, description=p.description, suggested_correction=p.suggested_correction)
    round_item.status=WorkflowRoundStatus.changes_requested
    db.add(item); db.commit(); db.refresh(item); return item

@router.get('/workflow/rounds/{round_id}/observations', response_model=list[WorkflowObservationOut])
def list_workflow_observations(round_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    round_item=db.scalar(select(PlanningReviewRound).join(Planning).join(Teacher).where(PlanningReviewRound.id==round_id, Teacher.institution_id==user.institution_id))
    if not round_item: raise HTTPException(404, 'Ronda no encontrada')
    return list(db.scalars(select(PlanningWorkflowObservation).where(PlanningWorkflowObservation.review_round_id==round_id).order_by(PlanningWorkflowObservation.created_at)))

@router.post('/workflow/observations/{observation_id}/status', response_model=WorkflowObservationOut)
def update_workflow_observation(observation_id: str, p: WorkflowObservationUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item=db.scalar(select(PlanningWorkflowObservation).join(PlanningReviewRound).join(Planning).join(Teacher).where(PlanningWorkflowObservation.id==observation_id, Teacher.institution_id==user.institution_id))
    if not item: raise HTTPException(404, 'Observación no encontrada')
    try: status=WorkflowObservationStatus(p.status)
    except ValueError: raise HTTPException(422, 'Estado inválido')
    if status in {WorkflowObservationStatus.accepted, WorkflowObservationStatus.closed, WorkflowObservationStatus.rejected} and user.role not in MANAGER_ROLES and item.author_user_id != user.id: raise HTTPException(403, 'No autorizado')
    item.status=status
    if status in {WorkflowObservationStatus.accepted, WorkflowObservationStatus.closed, WorkflowObservationStatus.rejected}: item.resolved_by_user_id=user.id; item.resolved_at=datetime.utcnow()
    db.commit(); db.refresh(item); return item

@router.post('/workflow/rounds/{round_id}/complete', response_model=WorkflowRoundOut)
def complete_review_round(round_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item=db.scalar(select(PlanningReviewRound).join(Planning).join(Teacher).where(PlanningReviewRound.id==round_id, Teacher.institution_id==user.institution_id))
    if not item: raise HTTPException(404, 'Ronda no encontrada')
    if user.id != item.reviewer_user_id and user.role not in MANAGER_ROLES: raise HTTPException(403, 'No autorizado')
    open_count=len(list(db.scalars(select(PlanningWorkflowObservation).where(PlanningWorkflowObservation.review_round_id==round_id, PlanningWorkflowObservation.status.in_(OPEN_OBSERVATION_STATUSES)))))
    if not can_complete_round(open_count): raise HTTPException(409, 'Existen observaciones pendientes')
    item.status=WorkflowRoundStatus.completed; item.completed_at=datetime.utcnow(); db.commit(); db.refresh(item); return item

@router.post('/workflow/plannings/{planning_id}/approvals', response_model=WorkflowApprovalOut, status_code=201)
def create_workflow_approval(planning_id: str, p: WorkflowApprovalCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user); scoped_planning(db, planning_id, user)
    approver=db.scalar(select(User).where(User.id==p.approver_user_id, User.institution_id==user.institution_id, User.is_active==True))
    if not approver: raise HTTPException(404, 'Aprobador no encontrado')
    item=PlanningWorkflowApproval(planning_id=planning_id, stage_order=p.stage_order, stage_name=p.stage_name, approver_user_id=approver.id)
    db.add(item)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409, 'La etapa de aprobación ya existe')
    db.refresh(item); return item

@router.get('/workflow/plannings/{planning_id}/approvals', response_model=list[WorkflowApprovalOut])
def list_workflow_approvals(planning_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scoped_planning(db, planning_id, user)
    return list(db.scalars(select(PlanningWorkflowApproval).where(PlanningWorkflowApproval.planning_id==planning_id).order_by(PlanningWorkflowApproval.stage_order)))

@router.post('/workflow/approvals/{approval_id}/decide', response_model=WorkflowApprovalOut)
def decide_workflow_approval(approval_id: str, p: WorkflowApprovalDecision, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item=db.scalar(select(PlanningWorkflowApproval).join(Planning).join(Teacher).where(PlanningWorkflowApproval.id==approval_id, Teacher.institution_id==user.institution_id))
    if not item: raise HTTPException(404, 'Aprobación no encontrada')
    if user.id != item.approver_user_id and user.role not in {UserRole.admin, UserRole.rector}: raise HTTPException(403, 'No autorizado')
    if p.decision not in {'approved','rejected'}: raise HTTPException(422, 'Decisión inválida')
    earlier=list(db.scalars(select(PlanningWorkflowApproval).where(PlanningWorkflowApproval.planning_id==item.planning_id, PlanningWorkflowApproval.stage_order < item.stage_order)))
    if p.decision=='approved' and any(x.status != WorkflowApprovalStatus.approved for x in earlier): raise HTTPException(409, 'Las etapas anteriores deben aprobarse primero')
    item.status=WorkflowApprovalStatus(p.decision); item.comment=p.comment; item.decided_at=datetime.utcnow(); db.commit(); db.refresh(item); return item

@router.get('/workflow/plannings/{planning_id}/summary', response_model=WorkflowSummary)
def workflow_summary(planning_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scoped_planning(db, planning_id, user)
    rounds=list(db.scalars(select(PlanningReviewRound).where(PlanningReviewRound.planning_id==planning_id)))
    observations=list(db.scalars(select(PlanningWorkflowObservation).join(PlanningReviewRound).where(PlanningReviewRound.planning_id==planning_id)))
    approvals=list(db.scalars(select(PlanningWorkflowApproval).where(PlanningWorkflowApproval.planning_id==planning_id).order_by(PlanningWorkflowApproval.stage_order)))
    open_count=sum(1 for x in observations if x.status in OPEN_OBSERVATION_STATUSES)
    return WorkflowSummary(rounds=len(rounds), open_observations=open_count, overdue_rounds=sum(1 for x in rounds if round_is_overdue(x)), pending_approvals=sum(1 for x in approvals if x.status==WorkflowApprovalStatus.pending), approved_stages=sum(1 for x in approvals if x.status==WorkflowApprovalStatus.approved), ready_for_publication=workflow_ready_for_publication(open_count, approvals))


# --- EAIOS Foundation v1.8 API ---------------------------------------------
import json as _json
from time import perf_counter as _perf_counter


def _ensure_system_planning_agent(db: Session, user: User) -> AgentDefinition:
    item = db.scalar(select(AgentDefinition).where(
        AgentDefinition.institution_id == user.institution_id,
        AgentDefinition.agent_code == 'EA-002',
        AgentDefinition.version == '1.0.0',
    ))
    if item:
        return item
    item = AgentDefinition(
        institution_id=user.institution_id,
        agent_code='EA-002', name='Planning Agent', version='1.0.0', domain='planning',
        description='Genera propuestas pedagógicas estructuradas sin modificar textos curriculares oficiales.',
        capabilities_json=_json.dumps(['planning.generate','planning.validate','dua.suggest'], ensure_ascii=False),
        permissions_json=_json.dumps(['planning.create'], ensure_ascii=False),
        provider_key='mock-deterministic', status=AgentStatus.active, is_system=True,
        created_by_user_id=user.id,
    )
    db.add(item); db.commit(); db.refresh(item); return item

@router.post('/eaios/bootstrap', response_model=AgentOut, status_code=201)
def bootstrap_eaios(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    return _ensure_system_planning_agent(db, user)

@router.post('/eaios/agents', response_model=AgentOut, status_code=201)
def create_agent(p: AgentCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    item=AgentDefinition(institution_id=user.institution_id, agent_code=p.agent_code, name=p.name, version=p.version, domain=p.domain, description=p.description, capabilities_json=_json.dumps(p.capabilities,ensure_ascii=False), permissions_json=_json.dumps(p.permissions,ensure_ascii=False), provider_key=p.provider_key, created_by_user_id=user.id)
    db.add(item)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,'El agente y versión ya existen')
    db.refresh(item); return item

@router.get('/eaios/agents', response_model=list[AgentOut])
def list_agents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(AgentDefinition).where(AgentDefinition.institution_id==user.institution_id).order_by(AgentDefinition.agent_code, AgentDefinition.version)))

@router.post('/eaios/tools', response_model=ToolOut, status_code=201)
def create_ai_tool(p: ToolCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    item=AIToolDefinition(institution_id=user.institution_id, tool_code=p.tool_code, name=p.name, version=p.version, description=p.description, required_permission=p.required_permission, configuration_json=_json.dumps(p.configuration,ensure_ascii=False), created_by_user_id=user.id)
    db.add(item)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,'La herramienta y versión ya existen')
    db.refresh(item); return item

@router.get('/eaios/tools', response_model=list[ToolOut])
def list_ai_tools(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(AIToolDefinition).where(AIToolDefinition.institution_id==user.institution_id).order_by(AIToolDefinition.tool_code)))

@router.post('/eaios/sessions', response_model=AISessionOut, status_code=201)
def create_ai_session(p: AISessionCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item=AISession(institution_id=user.institution_id,user_id=user.id,purpose=p.purpose,context_json=_json.dumps(p.context,ensure_ascii=False))
    db.add(item); db.commit(); db.refresh(item); return item

@router.get('/eaios/sessions', response_model=list[AISessionOut])
def list_ai_sessions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(AISession).where(AISession.institution_id==user.institution_id).order_by(AISession.created_at.desc()).limit(100)))

@router.post('/eaios/execute', response_model=AgentExecutionOut, status_code=201)
def execute_ai_agent(p: AgentExecutionRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    session=db.scalar(select(AISession).where(AISession.id==p.session_id,AISession.institution_id==user.institution_id))
    if not session: raise HTTPException(404,'Sesión IA no encontrada')
    agent=db.scalar(select(AgentDefinition).where(AgentDefinition.institution_id==user.institution_id,AgentDefinition.agent_code==p.agent_code,AgentDefinition.status==AgentStatus.active).order_by(AgentDefinition.created_at.desc()))
    if not agent and p.agent_code=='EA-002': agent=_ensure_system_planning_agent(db,user)
    if not agent: raise HTTPException(404,'Agente activo no encontrado')
    execution=AIExecution(institution_id=user.institution_id,session_id=session.id,agent_definition_id=agent.id,requested_by_user_id=user.id,input_json=_json.dumps(p.input,ensure_ascii=False),status=AIExecutionStatus.running,provider_key=agent.provider_key,started_at=datetime.utcnow())
    db.add(execution); db.commit(); db.refresh(execution)
    try:
        output,duration=execute_agent(agent.provider_key,agent.agent_code,session.context_json,execution.input_json)
        execution.output_json=_json.dumps(output,ensure_ascii=False)
        execution.duration_ms=duration; execution.tokens_input=len(execution.input_json.split()); execution.tokens_output=len(execution.output_json.split())
        execution.status=AIExecutionStatus.completed; execution.completed_at=datetime.utcnow(); session.status=AISessionStatus.completed; session.completed_at=datetime.utcnow()
    except Exception as exc:
        execution.status=AIExecutionStatus.failed; execution.error_message=str(exc); execution.completed_at=datetime.utcnow(); session.status=AISessionStatus.failed
    db.commit(); db.refresh(execution); return execution

@router.get('/eaios/executions', response_model=list[AgentExecutionOut])
def list_ai_executions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(AIExecution).where(AIExecution.institution_id==user.institution_id).order_by(AIExecution.created_at.desc()).limit(200)))

@router.get('/eaios/summary', response_model=EAIOSSummary)
def eaios_summary(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    agents=list(db.scalars(select(AgentDefinition).where(AgentDefinition.institution_id==user.institution_id)))
    tools=list(db.scalars(select(AIToolDefinition).where(AIToolDefinition.institution_id==user.institution_id)))
    sessions=list(db.scalars(select(AISession).where(AISession.institution_id==user.institution_id)))
    executions=list(db.scalars(select(AIExecution).where(AIExecution.institution_id==user.institution_id)))
    return EAIOSSummary(agents=len(agents),active_agents=sum(1 for x in agents if x.status==AgentStatus.active),tools=len(tools),sessions=len(sessions),executions=len(executions),successful_executions=sum(1 for x in executions if x.status==AIExecutionStatus.completed),failed_executions=sum(1 for x in executions if x.status==AIExecutionStatus.failed))


# --- Enterprise Cognitive Runtime v2.0 API ---------------------------------
@router.get('/eaios/runtime/capabilities', response_model=CognitiveRuntimeCapabilities)
def cognitive_runtime_capabilities(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    agents = list(db.scalars(select(AgentDefinition.agent_code).where(
        AgentDefinition.institution_id == user.institution_id,
        AgentDefinition.status == AgentStatus.active,
    )))
    return CognitiveRuntimeCapabilities(
        runtime_version='2.0.0',
        providers=sorted(PROVIDERS),
        skills=default_skill_registry().names(),
        agents=sorted(set(agents)),
    )


@router.post('/eaios/runtime/execute', response_model=CognitiveRuntimeOut, status_code=201)
def execute_cognitive_runtime(p: CognitiveRuntimeRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    session = db.scalar(select(AISession).where(
        AISession.id == p.session_id,
        AISession.institution_id == user.institution_id,
    ))
    if not session:
        raise HTTPException(404, 'Sesión IA no encontrada')
    agent = db.scalar(select(AgentDefinition).where(
        AgentDefinition.institution_id == user.institution_id,
        AgentDefinition.agent_code == p.agent_code,
        AgentDefinition.status == AgentStatus.active,
    ).order_by(AgentDefinition.created_at.desc()))
    if not agent and p.agent_code == 'EA-002':
        agent = _ensure_system_planning_agent(db, user)
    if not agent:
        raise HTTPException(404, 'Agente activo no encontrado')
    execution = AIExecution(
        institution_id=user.institution_id, session_id=session.id,
        agent_definition_id=agent.id, requested_by_user_id=user.id,
        input_json=_json.dumps(p.input, ensure_ascii=False),
        status=AIExecutionStatus.running, provider_key=agent.provider_key,
        started_at=datetime.utcnow(),
    )
    db.add(execution); db.commit(); db.refresh(execution)
    runtime = EnterpriseCognitiveRuntime()
    try:
        institution = db.get(Institution, user.institution_id)
        runtime_result = runtime.execute(
            provider_key=agent.provider_key, agent_code=agent.agent_code,
            institution_id=user.institution_id, user_id=user.id, purpose=session.purpose,
            institution={'country': institution.country, 'planning_methodology': institution.planning_methodology} if institution else {},
            session_context=_json.loads(session.context_json or '{}'), payload=p.input,
        )
        if runtime_result.quality_score < p.minimum_quality:
            raise ValueError(f'La calidad {runtime_result.quality_score}% no alcanza el mínimo {p.minimum_quality}%')
        execution.output_json = _json.dumps({'output': runtime_result.output, 'trace': runtime_result.trace}, ensure_ascii=False)
        execution.duration_ms = runtime_result.duration_ms
        execution.tokens_input = len(execution.input_json.split())
        execution.tokens_output = len(execution.output_json.split())
        execution.status = AIExecutionStatus.completed
        execution.completed_at = datetime.utcnow()
        session.status = AISessionStatus.completed
        session.completed_at = datetime.utcnow()
        audit(db, institution_id=user.institution_id, user_id=user.id, module='eaios.runtime',
              entity_type='AIExecution', entity_id=execution.id, action='cognitive_runtime.executed',
              after={'agent_code': agent.agent_code, 'provider': agent.provider_key, 'quality_score': runtime_result.quality_score})
        db.commit(); db.refresh(execution)
        return CognitiveRuntimeOut(
            execution_id=execution.id, status=execution.status.value,
            provider_key=agent.provider_key, quality_score=runtime_result.quality_score,
            duration_ms=runtime_result.duration_ms, output=runtime_result.output, trace=runtime_result.trace,
        )
    except Exception as exc:
        execution.status = AIExecutionStatus.failed
        execution.error_message = str(exc)
        execution.completed_at = datetime.utcnow()
        session.status = AISessionStatus.failed
        db.commit()
        raise HTTPException(422, str(exc))

# ---------------------------------------------------------------------------
# EduCore Kernel Sprint 1 v1.9
# ---------------------------------------------------------------------------
@router.post('/kernel/organizations', response_model=OrganizationOut, status_code=201)
def create_kernel_organization(p: OrganizationCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    item = Organization(**p.model_dump())
    db.add(item)
    try:
        db.flush()
        audit(db, institution_id=user.institution_id, user_id=user.id, module='kernel.identity',
              entity_type='Organization', entity_id=item.id, action='organization.created', after=p.model_dump())
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'La organización ya existe')
    db.refresh(item)
    return item

@router.get('/kernel/organizations', response_model=list[OrganizationOut])
def list_kernel_organizations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    return list(db.scalars(select(Organization).order_by(Organization.commercial_name)))

@router.put('/kernel/configuration', response_model=ConfigurationOut)
def upsert_kernel_configuration(p: ConfigurationUpsert, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    item = db.scalar(select(ConfigurationEntry).where(
        ConfigurationEntry.institution_id == user.institution_id,
        ConfigurationEntry.scope == p.scope,
        ConfigurationEntry.scope_id == p.scope_id,
        ConfigurationEntry.key == p.key,
    ))
    before = None
    if item:
        before = {'value': REDACTED if item.is_secret else json.loads(item.value_json), 'version': item.version}
        item.value_json = json.dumps(p.value, ensure_ascii=False)
        item.is_secret = p.is_secret
        item.version += 1
        item.updated_by_user_id = user.id
        action = 'configuration.updated'
    else:
        item = ConfigurationEntry(
            institution_id=user.institution_id, scope=p.scope, scope_id=p.scope_id,
            key=p.key, value_json=json.dumps(p.value, ensure_ascii=False),
            is_secret=p.is_secret, updated_by_user_id=user.id,
        )
        db.add(item)
        action = 'configuration.created'
    db.flush()
    audit(db, institution_id=user.institution_id, user_id=user.id, module='kernel.configuration',
          entity_type='ConfigurationEntry', entity_id=item.id, action=action, before=before,
          after={'scope': p.scope, 'scope_id': p.scope_id, 'key': p.key,
                 'value': REDACTED if p.is_secret else p.value, 'version': item.version})
    db.commit(); db.refresh(item)
    return ConfigurationOut(
        id=item.id, institution_id=item.institution_id, scope=item.scope, scope_id=item.scope_id,
        key=item.key, value=None if item.is_secret else json.loads(item.value_json),
        is_secret=item.is_secret, version=item.version, updated_at=item.updated_at,
    )

@router.get('/kernel/configuration', response_model=list[ConfigurationOut])
def list_kernel_configuration(scope: str | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = select(ConfigurationEntry).where(ConfigurationEntry.institution_id == user.institution_id)
    if scope:
        query = query.where(ConfigurationEntry.scope == scope)
    items = list(db.scalars(query.order_by(ConfigurationEntry.scope, ConfigurationEntry.key)))
    return [ConfigurationOut(
        id=x.id, institution_id=x.institution_id, scope=x.scope, scope_id=x.scope_id,
        key=x.key, value=None if x.is_secret else json.loads(x.value_json), is_secret=x.is_secret,
        version=x.version, updated_at=x.updated_at,
    ) for x in items]

@router.get('/kernel/audit', response_model=list[AuditEntryOut])
def list_kernel_audit(module: str | None = None, entity_type: str | None = None,
                      limit: int = 100, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    manager(user)
    query = select(KernelAuditEntry).where(KernelAuditEntry.institution_id == user.institution_id)
    if module:
        query = query.where(KernelAuditEntry.module == module)
    if entity_type:
        query = query.where(KernelAuditEntry.entity_type == entity_type)
    return list(db.scalars(query.order_by(KernelAuditEntry.created_at.desc()).limit(min(max(limit, 1), 500))))

@router.get('/kernel/summary', response_model=KernelSummary)
def kernel_summary(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from sqlalchemy import func
    return KernelSummary(
        organizations=db.scalar(select(func.count()).select_from(Organization)) or 0,
        configuration_entries=db.scalar(select(func.count()).select_from(ConfigurationEntry).where(ConfigurationEntry.institution_id == user.institution_id)) or 0,
        audit_entries=db.scalar(select(func.count()).select_from(KernelAuditEntry).where(KernelAuditEntry.institution_id == user.institution_id)) or 0,
        active_sessions=db.scalar(select(func.count()).select_from(UserSession).where(
            UserSession.institution_id == user.institution_id, UserSession.status == UserSessionStatus.active)) or 0,
    )


# ---------------------------------------------------------------------------
# VPS-002 Enterprise Institution Management v2.2
# ---------------------------------------------------------------------------
def _institution_snapshot(item: Institution) -> dict:
    return {
        'organization_id': item.organization_id, 'code': item.code, 'name': item.name,
        'legal_name': item.legal_name, 'tax_identifier': item.tax_identifier,
        'country': item.country, 'province': item.province, 'city': item.city,
        'address': item.address, 'phone': item.phone, 'email': item.email,
        'website': item.website, 'logo_url': item.logo_url, 'timezone': item.timezone,
        'language': item.language, 'country_pack': item.country_pack,
        'planning_methodology': item.planning_methodology,
        'status': item.status.value if hasattr(item.status, 'value') else item.status,
    }

@router.get('/institution-management/organizations', response_model=list[OrganizationOut])
def management_organizations(user: User = Depends(require_permission(Permission.ORGANIZATIONS_MANAGE)), db: Session = Depends(get_db)):
    return list(db.scalars(select(Organization).order_by(Organization.commercial_name)))

@router.patch('/institution-management/organizations/{organization_id}', response_model=OrganizationOut)
def update_management_organization(organization_id: str, p: OrganizationCreate, request: Request,
        user: User = Depends(require_permission(Permission.ORGANIZATIONS_MANAGE)), db: Session = Depends(get_db)):
    item = db.get(Organization, organization_id)
    if not item: raise HTTPException(404, 'Organización no encontrada')
    before = {k:getattr(item,k) for k in p.model_fields}
    for key,value in p.model_dump().items(): setattr(item,key,value)
    audit(db,institution_id=user.institution_id,user_id=user.id,module='institution.management',entity_type='Organization',entity_id=item.id,
          action='organization.updated',before=before,after=p.model_dump(),ip_address=request.client.host if request.client else None)
    db.commit(); db.refresh(item); return item

@router.post('/institution-management/institutions', response_model=InstitutionOut, status_code=201)
def create_management_institution(p: InstitutionCreate, request: Request,
        user: User = Depends(require_permission(Permission.INSTITUTIONS_MANAGE)), db: Session = Depends(get_db)):
    if p.organization_id and not db.get(Organization,p.organization_id): raise HTTPException(422,'Organización no encontrada')
    item=Institution(**p.model_dump())
    db.add(item)
    try:
        db.flush()
        db.add(PlanningTemplate(institution_id=item.id))
        audit(db,institution_id=user.institution_id,user_id=user.id,module='institution.management',entity_type='Institution',entity_id=item.id,
              action='institution.created',after=_institution_snapshot(item),ip_address=request.client.host if request.client else None)
        db.commit()
    except IntegrityError:
        db.rollback(); raise HTTPException(409,'La institución ya existe')
    db.refresh(item); return item

@router.get('/institution-management/institutions', response_model=list[InstitutionOut])
def list_management_institutions(organization_id: str | None = None, status: InstitutionStatus | None = None,
        user: User = Depends(require_permission(Permission.INSTITUTIONS_MANAGE)), db: Session = Depends(get_db)):
    query=select(Institution)
    if organization_id: query=query.where(Institution.organization_id==organization_id)
    if status: query=query.where(Institution.status==status)
    return list(db.scalars(query.order_by(Institution.name)))

@router.get('/institution-management/institutions/{institution_id}', response_model=InstitutionOut)
def get_management_institution(institution_id: str, user: User = Depends(require_permission(Permission.INSTITUTIONS_MANAGE)), db: Session = Depends(get_db)):
    item=db.get(Institution,institution_id)
    if not item: raise HTTPException(404,'Institución no encontrada')
    return item

@router.patch('/institution-management/institutions/{institution_id}', response_model=InstitutionOut)
def update_management_institution(institution_id: str, p: InstitutionUpdate, request: Request,
        user: User = Depends(require_permission(Permission.INSTITUTIONS_MANAGE)), db: Session = Depends(get_db)):
    item=db.get(Institution,institution_id)
    if not item: raise HTTPException(404,'Institución no encontrada')
    before=_institution_snapshot(item)
    data=p.model_dump(exclude_unset=True)
    if data.get('organization_id') and not db.get(Organization,data['organization_id']): raise HTTPException(422,'Organización no encontrada')
    for key,value in data.items(): setattr(item,key,value)
    audit(db,institution_id=user.institution_id,user_id=user.id,module='institution.management',entity_type='Institution',entity_id=item.id,
          action='institution.updated',before=before,after=_institution_snapshot(item),ip_address=request.client.host if request.client else None)
    db.commit(); db.refresh(item); return item

@router.post('/institution-management/institutions/{institution_id}/status', response_model=InstitutionOut)
def change_management_institution_status(institution_id: str, status: InstitutionStatus, request: Request,
        user: User = Depends(require_permission(Permission.INSTITUTIONS_MANAGE)), db: Session = Depends(get_db)):
    item=db.get(Institution,institution_id)
    if not item: raise HTTPException(404,'Institución no encontrada')
    before={'status':item.status.value}; item.status=status
    audit(db,institution_id=user.institution_id,user_id=user.id,module='institution.management',entity_type='Institution',entity_id=item.id,
          action=f'institution.{status.value}',before=before,after={'status':status.value},ip_address=request.client.host if request.client else None)
    db.commit(); db.refresh(item); return item

@router.post('/institution-management/institutions/{institution_id}/contacts', response_model=InstitutionContactOut, status_code=201)
def create_institution_contact(institution_id: str, p: InstitutionContactCreate, request: Request,
        user: User = Depends(require_permission(Permission.INSTITUTIONS_MANAGE)), db: Session = Depends(get_db)):
    if not db.get(Institution,institution_id): raise HTTPException(404,'Institución no encontrada')
    if p.is_primary:
        for old in db.scalars(select(InstitutionContact).where(InstitutionContact.institution_id==institution_id)): old.is_primary=False
    item=InstitutionContact(institution_id=institution_id,**p.model_dump()); db.add(item); db.flush()
    audit(db,institution_id=user.institution_id,user_id=user.id,module='institution.management',entity_type='InstitutionContact',entity_id=item.id,
          action='institution.contact.created',after=p.model_dump(),ip_address=request.client.host if request.client else None)
    db.commit(); db.refresh(item); return item

@router.get('/institution-management/institutions/{institution_id}/contacts', response_model=list[InstitutionContactOut])
def list_institution_contacts(institution_id: str, user: User = Depends(require_permission(Permission.INSTITUTIONS_MANAGE)), db: Session = Depends(get_db)):
    return list(db.scalars(select(InstitutionContact).where(InstitutionContact.institution_id==institution_id).order_by(InstitutionContact.is_primary.desc(),InstitutionContact.full_name)))

@router.post('/institution-management/institutions/{institution_id}/campuses', response_model=CampusOut, status_code=201)
def create_management_campus(institution_id: str, p: CampusManagementCreate, request: Request,
        user: User = Depends(require_permission(Permission.INSTITUTIONS_MANAGE)), db: Session = Depends(get_db)):
    if not db.get(Institution,institution_id): raise HTTPException(404,'Institución no encontrada')
    item=Campus(institution_id=institution_id,**p.model_dump()); db.add(item)
    try:
        db.flush()
        audit(db,institution_id=user.institution_id,user_id=user.id,module='institution.management',entity_type='Campus',entity_id=item.id,
              action='campus.created',after=p.model_dump(),ip_address=request.client.host if request.client else None)
        db.commit()
    except IntegrityError:
        db.rollback(); raise HTTPException(409,'El código de sede ya existe')
    db.refresh(item); return item

@router.get('/institution-management/institutions/{institution_id}/campuses', response_model=list[CampusOut])
def list_management_campuses(institution_id: str, user: User = Depends(require_permission(Permission.INSTITUTIONS_MANAGE)), db: Session = Depends(get_db)):
    return list(db.scalars(select(Campus).where(Campus.institution_id==institution_id).order_by(Campus.name)))

@router.patch('/institution-management/campuses/{campus_id}', response_model=CampusOut)
def update_management_campus(campus_id: str, p: CampusManagementUpdate, request: Request,
        user: User = Depends(require_permission(Permission.INSTITUTIONS_MANAGE)), db: Session = Depends(get_db)):
    item=db.get(Campus,campus_id)
    if not item: raise HTTPException(404,'Sede no encontrada')
    before={'code':item.code,'name':item.name,'address':item.address,'city':item.city,'status':item.status.value}
    for key,value in p.model_dump(exclude_unset=True).items(): setattr(item,key,value)
    audit(db,institution_id=user.institution_id,user_id=user.id,module='institution.management',entity_type='Campus',entity_id=item.id,
          action='campus.updated',before=before,after={'code':item.code,'name':item.name,'address':item.address,'city':item.city,'status':item.status.value},
          ip_address=request.client.host if request.client else None)
    db.commit(); db.refresh(item); return item

@router.get('/institution-management/summary', response_model=InstitutionManagementSummary)
def institution_management_summary(user: User = Depends(require_permission(Permission.INSTITUTIONS_MANAGE)), db: Session = Depends(get_db)):
    from sqlalchemy import func
    return InstitutionManagementSummary(
        organizations=db.scalar(select(func.count()).select_from(Organization)) or 0,
        institutions=db.scalar(select(func.count()).select_from(Institution)) or 0,
        active_institutions=db.scalar(select(func.count()).select_from(Institution).where(Institution.status==InstitutionStatus.active)) or 0,
        campuses=db.scalar(select(func.count()).select_from(Campus)) or 0,
        contacts=db.scalar(select(func.count()).select_from(InstitutionContact)) or 0,
    )


# VPS-003 Enterprise User & Access Management
@router.post('/access-management/invitations', response_model=UserInvitationOut, status_code=201)
def invite_user(p: UserInvitationCreate, request: Request, user: User = Depends(require_permission(Permission.USERS_MANAGE)), db: Session = Depends(get_db)):
    if db.scalar(select(User.id).where(User.email == p.email)):
        raise HTTPException(409, 'El correo ya pertenece a un usuario')
    raw = secrets.token_urlsafe(32)
    item = UserInvitation(institution_id=user.institution_id,email=p.email,full_name=p.full_name,role=p.role,
        token_hash=hashlib.sha256(raw.encode()).hexdigest(),invited_by_user_id=user.id,
        expires_at=datetime.utcnow()+timedelta(hours=p.expires_hours))
    db.add(item); db.flush()
    audit(db,institution_id=user.institution_id,user_id=user.id,module='access.management',entity_type='UserInvitation',entity_id=item.id,
          action='user.invited',after={'email':p.email,'role':p.role.value},ip_address=request.client.host if request.client else None)
    db.commit(); db.refresh(item)
    result=UserInvitationOut.model_validate(item).model_dump(); result['development_token']=raw
    return result

@router.get('/access-management/invitations', response_model=list[UserInvitationOut])
def list_invitations(user: User = Depends(require_permission(Permission.USERS_MANAGE)), db: Session = Depends(get_db)):
    return list(db.scalars(select(UserInvitation).where(UserInvitation.institution_id==user.institution_id).order_by(UserInvitation.created_at.desc())))

@router.post('/access-management/invitations/accept', response_model=UserOut, status_code=201)
def accept_invitation(p: AcceptInvitationRequest, db: Session = Depends(get_db)):
    token_hash=hashlib.sha256(p.token.encode()).hexdigest()
    inv=db.scalar(select(UserInvitation).where(UserInvitation.token_hash==token_hash))
    if not inv or inv.accepted_at or inv.revoked_at or inv.expires_at < datetime.utcnow():
        raise HTTPException(400,'Invitación inválida o expirada')
    item=User(institution_id=inv.institution_id,full_name=inv.full_name,email=inv.email,password_hash=hash_password(p.password),role=inv.role)
    db.add(item); inv.accepted_at=datetime.utcnow(); db.commit(); db.refresh(item); return item

@router.post('/access-management/users/{user_id}/status', response_model=UserOut)
def change_user_access_status(user_id: str, active: bool, request: Request,
        actor: User = Depends(require_permission(Permission.USERS_MANAGE)), db: Session = Depends(get_db)):
    item=db.scalar(select(User).where(User.id==user_id,User.institution_id==actor.institution_id))
    if not item: raise HTTPException(404,'Usuario no encontrado')
    if item.id==actor.id and not active: raise HTTPException(422,'No puede bloquear su propia cuenta')
    before={'is_active':item.is_active}; item.is_active=active
    if not active:
        for session in db.scalars(select(UserSession).where(UserSession.user_id==item.id,UserSession.status==UserSessionStatus.active)):
            session.status=UserSessionStatus.revoked; session.revoked_at=datetime.utcnow()
    audit(db,institution_id=actor.institution_id,user_id=actor.id,module='access.management',entity_type='User',entity_id=item.id,
          action='user.reactivated' if active else 'user.blocked',before=before,after={'is_active':active},ip_address=request.client.host if request.client else None)
    db.commit(); db.refresh(item); return item

@router.post('/access-management/users/{user_id}/revoke-sessions')
def revoke_all_user_sessions(user_id: str, request: Request, actor: User = Depends(require_permission(Permission.USERS_MANAGE)), db: Session = Depends(get_db)):
    item=db.scalar(select(User).where(User.id==user_id,User.institution_id==actor.institution_id))
    if not item: raise HTTPException(404,'Usuario no encontrado')
    count=0
    for session in db.scalars(select(UserSession).where(UserSession.user_id==item.id,UserSession.status==UserSessionStatus.active)):
        session.status=UserSessionStatus.revoked; session.revoked_at=datetime.utcnow(); count+=1
    audit(db,institution_id=actor.institution_id,user_id=actor.id,module='access.management',entity_type='User',entity_id=item.id,
          action='user.sessions.revoked',after={'count':count},ip_address=request.client.host if request.client else None)
    db.commit(); return {'revoked_sessions':count}

@router.post('/access-management/users/{user_id}/campuses', response_model=UserCampusAssignmentOut, status_code=201)
def assign_user_campus(user_id: str, p: UserCampusAssignmentCreate, actor: User = Depends(require_permission(Permission.USERS_MANAGE)), db: Session = Depends(get_db)):
    item=db.scalar(select(User).where(User.id==user_id,User.institution_id==actor.institution_id)); campus=db.get(Campus,p.campus_id)
    if not item: raise HTTPException(404,'Usuario no encontrado')
    if not campus or campus.institution_id!=actor.institution_id: raise HTTPException(404,'Sede no encontrada')
    if p.is_primary:
        for old in db.scalars(select(UserCampusAssignment).where(UserCampusAssignment.user_id==user_id)): old.is_primary=False
    assignment=UserCampusAssignment(institution_id=actor.institution_id,user_id=user_id,campus_id=p.campus_id,is_primary=p.is_primary)
    db.add(assignment)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,'El usuario ya está asignado a la sede')
    db.refresh(assignment); return assignment

@router.get('/access-management/users/{user_id}/campuses', response_model=list[UserCampusAssignmentOut])
def list_user_campuses(user_id: str, actor: User = Depends(require_permission(Permission.USERS_MANAGE)), db: Session = Depends(get_db)):
    item=db.scalar(select(User).where(User.id==user_id,User.institution_id==actor.institution_id))
    if not item: raise HTTPException(404,'Usuario no encontrado')
    return list(db.scalars(select(UserCampusAssignment).where(UserCampusAssignment.user_id==user_id).order_by(UserCampusAssignment.is_primary.desc())))

@router.post('/access-management/import', response_model=BulkUserImportResult)
def bulk_import_users(file: UploadFile = File(...), actor: User = Depends(require_permission(Permission.USERS_MANAGE)), db: Session = Depends(get_db)):
    if not file.filename or not file.filename.lower().endswith('.csv'): raise HTTPException(422,'Se requiere un archivo CSV')
    rows=list(csv.DictReader(StringIO(file.file.read().decode('utf-8-sig')))); created=0; skipped=0; errors=[]
    for idx,row in enumerate(rows,start=2):
        try:
            email=(row.get('email') or '').strip().lower(); name=(row.get('full_name') or '').strip(); role=UserRole((row.get('role') or 'teacher').strip().lower())
            if not email or not name: raise ValueError('full_name y email son obligatorios')
            if db.scalar(select(User.id).where(User.email==email)): skipped+=1; continue
            password=(row.get('password') or secrets.token_urlsafe(10))
            db.add(User(institution_id=actor.institution_id,full_name=name,email=email,password_hash=hash_password(password),role=role)); created+=1
        except Exception as exc: errors.append(f'Fila {idx}: {exc}')
    db.commit(); return BulkUserImportResult(created=created,skipped=skipped,errors=errors)

@router.get('/access-management/summary', response_model=UserAccessSummary)
def access_summary(actor: User = Depends(require_permission(Permission.USERS_MANAGE)), db: Session = Depends(get_db)):
    from sqlalchemy import func
    now=datetime.utcnow()
    return UserAccessSummary(
      users=db.scalar(select(func.count()).select_from(User).where(User.institution_id==actor.institution_id)) or 0,
      active_users=db.scalar(select(func.count()).select_from(User).where(User.institution_id==actor.institution_id,User.is_active==True)) or 0,
      blocked_users=db.scalar(select(func.count()).select_from(User).where(User.institution_id==actor.institution_id,User.is_active==False)) or 0,
      pending_invitations=db.scalar(select(func.count()).select_from(UserInvitation).where(UserInvitation.institution_id==actor.institution_id,UserInvitation.accepted_at==None,UserInvitation.revoked_at==None,UserInvitation.expires_at>now)) or 0,
      active_sessions=db.scalar(select(func.count()).select_from(UserSession).where(UserSession.institution_id==actor.institution_id,UserSession.status==UserSessionStatus.active)) or 0)


@router.get('/planning-lifecycle/plannings/{planning_id}', response_model=PlanningLifecycleStateOut)
def planning_lifecycle_state(planning_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = scoped_planning(db, planning_id, user)
    actions = [PlanningLifecycleActionOut(code=a.code, label=a.label, target_status=a.target_status, requires_comment=a.requires_comment) for a in available_actions(item, user)]
    return PlanningLifecycleStateOut(planning_id=item.id, status=item.status, lifecycle_version=item.lifecycle_version, is_locked=item.locked_at is not None, locked_at=item.locked_at, locked_by_user_id=item.locked_by_user_id, available_actions=actions)


def _execute_lifecycle_action(planning_id: str, action: str, payload: PlanningLifecycleRequest, user: User, db: Session):
    item = scoped_planning(db, planning_id, user)
    if action == 'publish':
        open_count = len(list(db.scalars(select(PlanningWorkflowObservation).join(PlanningReviewRound).where(PlanningReviewRound.planning_id == item.id, PlanningWorkflowObservation.status.in_(OPEN_OBSERVATION_STATUSES)))))
        approvals = list(db.scalars(select(PlanningWorkflowApproval).where(PlanningWorkflowApproval.planning_id == item.id).order_by(PlanningWorkflowApproval.stage_order)))
        if approvals and not workflow_ready_for_publication(open_count, approvals):
            raise HTTPException(409, 'La publicación requiere observaciones cerradas y todas las aprobaciones completadas')
    try:
        row = lifecycle_transition(db, item, user, action, payload.comment, payload.minimum_quality)
    except LifecyclePermissionError as exc:
        raise HTTPException(403, str(exc))
    except LifecycleError as exc:
        raise HTTPException(409, str(exc))
    add_timeline(db, item, user.id, f'lifecycle.{action}', f'Transición ejecutada: {action}', metadata={'from_status': row.from_status.value, 'to_status': row.to_status.value, 'lifecycle_version': row.lifecycle_version})
    db.commit(); db.refresh(row)
    return row

@router.post('/planning-lifecycle/plannings/{planning_id}/submit', response_model=TransitionOut)
def lifecycle_submit(planning_id: str, p: PlanningLifecycleRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _execute_lifecycle_action(planning_id, 'submit', p, user, db)

@router.post('/planning-lifecycle/plannings/{planning_id}/return', response_model=TransitionOut)
def lifecycle_return(planning_id: str, p: PlanningLifecycleRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _execute_lifecycle_action(planning_id, 'return', p, user, db)

@router.post('/planning-lifecycle/plannings/{planning_id}/approve', response_model=TransitionOut)
def lifecycle_approve(planning_id: str, p: PlanningLifecycleRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _execute_lifecycle_action(planning_id, 'approve', p, user, db)

@router.post('/planning-lifecycle/plannings/{planning_id}/publish', response_model=TransitionOut)
def lifecycle_publish(planning_id: str, p: PlanningLifecycleRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _execute_lifecycle_action(planning_id, 'publish', p, user, db)

@router.post('/planning-lifecycle/plannings/{planning_id}/archive', response_model=TransitionOut)
def lifecycle_archive(planning_id: str, p: PlanningLifecycleRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _execute_lifecycle_action(planning_id, 'archive', p, user, db)

@router.post('/planning-lifecycle/plannings/{planning_id}/restore', response_model=TransitionOut)
def lifecycle_restore(planning_id: str, p: PlanningLifecycleRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _execute_lifecycle_action(planning_id, 'restore', p, user, db)

@router.post('/planning-engine/plannings/{planning_id}/validate', response_model=PlanningValidationRunOut)
def planning_engine_validate(planning_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = scoped_planning(db, planning_id, user)
    run = persist_validation(db, item, user.id)
    db.commit(); db.refresh(run)
    return run

@router.get('/planning-engine/plannings/{planning_id}/report', response_model=PlanningEngineReport)
def planning_engine_report(planning_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return validate_planning(scoped_planning(db, planning_id, user))

@router.post('/planning-engine/plannings/{planning_id}/recommendations', response_model=list[PlanningRecommendationOut])
def planning_engine_recommendations(planning_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = scoped_planning(db, planning_id, user)
    result = replace_recommendations(db, item, user.id)
    db.commit()
    for row in result: db.refresh(row)
    return result

@router.get('/planning-engine/plannings/{planning_id}/events', response_model=list[PlanningDomainEventOut])
def planning_engine_events(planning_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scoped_planning(db, planning_id, user)
    return list(db.scalars(select(PlanningDomainEvent).where(PlanningDomainEvent.planning_id == planning_id).order_by(PlanningDomainEvent.aggregate_version)))

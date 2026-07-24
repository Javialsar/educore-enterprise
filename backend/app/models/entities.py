from datetime import datetime
from enum import Enum
from uuid import uuid4
from sqlalchemy import Boolean, DateTime, Enum as SqlEnum, Float, ForeignKey, Integer, LargeBinary, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


def uid() -> str:
    return str(uuid4())


class UserRole(str, Enum):
    admin = 'admin'
    rector = 'rector'
    coordinator = 'coordinator'
    teacher = 'teacher'


class PlanningStatus(str, Enum):
    draft = 'draft'
    review = 'review'
    approved = 'approved'
    published = 'published'
    archived = 'archived'


class InstitutionStatus(str, Enum):
    active = 'active'
    suspended = 'suspended'
    archived = 'archived'


class Institution(Base):
    __tablename__ = 'institutions'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    organization_id: Mapped[str | None] = mapped_column(ForeignKey('kernel_organizations.id'), nullable=True, index=True)
    code: Mapped[str | None] = mapped_column(String(60), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    legal_name: Mapped[str | None] = mapped_column(String(180), nullable=True)
    tax_identifier: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    country: Mapped[str] = mapped_column(String(80), default='Ecuador')
    province: Mapped[str | None] = mapped_column(String(100), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    email: Mapped[str | None] = mapped_column(String(160), nullable=True)
    website: Mapped[str | None] = mapped_column(String(180), nullable=True)
    logo_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    timezone: Mapped[str] = mapped_column(String(80), default='America/Guayaquil')
    language: Mapped[str] = mapped_column(String(20), default='es')
    country_pack: Mapped[str] = mapped_column(String(80), default='EC')
    planning_methodology: Mapped[str] = mapped_column(String(30), default='ERCA')
    status: Mapped[InstitutionStatus] = mapped_column(SqlEnum(InstitutionStatus), default=InstitutionStatus.active, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    users: Mapped[list['User']] = relationship(back_populates='institution', cascade='all, delete-orphan')
    teachers: Mapped[list['Teacher']] = relationship(back_populates='institution', cascade='all, delete-orphan')
    templates: Mapped[list['PlanningTemplate']] = relationship(back_populates='institution', cascade='all, delete-orphan')




class InstitutionContact(Base):
    __tablename__ = 'institution_contacts'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    full_name: Mapped[str] = mapped_column(String(160))
    position: Mapped[str] = mapped_column(String(120), default='Responsable institucional')
    email: Mapped[str | None] = mapped_column(String(160), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class User(Base):
    __tablename__ = 'users'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    full_name: Mapped[str] = mapped_column(String(160))
    email: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(SqlEnum(UserRole), default=UserRole.teacher)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    access_expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    job_title: Mapped[str | None] = mapped_column(String(120), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    institution: Mapped[Institution] = relationship(back_populates='users')



class UserInvitation(Base):
    __tablename__ = 'user_invitations'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    email: Mapped[str] = mapped_column(String(160), index=True)
    full_name: Mapped[str] = mapped_column(String(160))
    role: Mapped[UserRole] = mapped_column(SqlEnum(UserRole), default=UserRole.teacher)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    invited_by_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class UserCampusAssignment(Base):
    __tablename__ = 'user_campus_assignments'
    __table_args__ = (UniqueConstraint('user_id','campus_id',name='uq_user_campus_assignment'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    campus_id: Mapped[str] = mapped_column(ForeignKey('campuses.id'), index=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Teacher(Base):
    __tablename__ = 'teachers'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    full_name: Mapped[str] = mapped_column(String(160), index=True)
    email: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    specialty: Mapped[str] = mapped_column(String(120), default='General')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    institution: Mapped[Institution] = relationship(back_populates='teachers')
    plannings: Mapped[list['Planning']] = relationship(back_populates='teacher', cascade='all, delete-orphan')


class PlanningTemplate(Base):
    __tablename__ = 'planning_templates'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    name: Mapped[str] = mapped_column(String(160), default='Formato institucional')
    header_text: Mapped[str] = mapped_column(Text, default='PLANIFICACIÓN MICROCURRICULAR')
    institutional_motto: Mapped[str | None] = mapped_column(Text, nullable=True)
    academic_year_label: Mapped[str] = mapped_column(String(80), default='AÑO LECTIVO')
    indicator_header: Mapped[str] = mapped_column(Text, default='INDICADORES DE EVALUACIÓN')
    skill_header: Mapped[str] = mapped_column(Text, default='DESTREZA CON CRITERIO DE DESEMPEÑO')
    strategies_header: Mapped[str] = mapped_column(Text, default='ESTRATEGIAS METODOLÓGICAS ACTIVAS PARA LA ENSEÑANZA Y APRENDIZAJE CON DUA E INSERCIÓN CURRICULAR')
    resources_header: Mapped[str] = mapped_column(Text, default='RECURSOS')
    assessment_header: Mapped[str] = mapped_column(Text, default='ACTIVIDADES EVALUATIVAS (Técnica e instrumentos)')
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    access_expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    job_title: Mapped[str | None] = mapped_column(String(120), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    institution: Mapped[Institution] = relationship(back_populates='templates')




class InstitutionalPlanningTemplate(Base):
    __tablename__ = 'institutional_planning_templates'
    __table_args__ = (UniqueConstraint('institution_id', 'name', name='uq_institutional_template_name'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    name: Mapped[str] = mapped_column(String(180))
    original_filename: Mapped[str] = mapped_column(String(255))
    docx_content: Mapped[bytes] = mapped_column(LargeBinary)
    logo_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    logo_content: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    field_mapping_json: Mapped[str] = mapped_column(Text, default='{}')
    signature_config_json: Mapped[str] = mapped_column(Text, default='[]')
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_by_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class CurriculumItem(Base):
    __tablename__ = 'curriculum_items'
    __table_args__ = (UniqueConstraint('country', 'code', 'version', name='uq_curriculum_code_version'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    country: Mapped[str] = mapped_column(String(80), default='Ecuador', index=True)
    level: Mapped[str] = mapped_column(String(100), index=True)
    subject: Mapped[str] = mapped_column(String(100), index=True)
    grade: Mapped[str] = mapped_column(String(100), index=True)
    item_type: Mapped[str] = mapped_column(String(40), index=True)
    code: Mapped[str] = mapped_column(String(60), index=True)
    text: Mapped[str] = mapped_column(Text)
    competency_symbol: Mapped[str | None] = mapped_column(String(60), nullable=True)
    insertion_symbol: Mapped[str | None] = mapped_column(String(60), nullable=True)
    version: Mapped[str] = mapped_column(String(40), default='2026')
    source_reference: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_official: Mapped[bool] = mapped_column(Boolean, default=True)


class CurriculumRelation(Base):
    __tablename__ = 'curriculum_relations'
    __table_args__ = (UniqueConstraint('source_item_id', 'target_item_id', 'relation_type', name='uq_curriculum_relation'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    source_item_id: Mapped[str] = mapped_column(ForeignKey('curriculum_items.id'), index=True)
    target_item_id: Mapped[str] = mapped_column(ForeignKey('curriculum_items.id'), index=True)
    relation_type: Mapped[str] = mapped_column(String(50), default='skill_indicator', index=True)
    is_official: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class CurriculumImportBatch(Base):
    __tablename__ = 'curriculum_import_batches'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    filename: Mapped[str] = mapped_column(String(255))
    imported_rows: Mapped[int] = mapped_column(Integer, default=0)
    skipped_rows: Mapped[int] = mapped_column(Integer, default=0)
    error_rows: Mapped[int] = mapped_column(Integer, default=0)
    created_by_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Planning(Base):
    __tablename__ = 'plannings'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    teacher_id: Mapped[str] = mapped_column(ForeignKey('teachers.id'), index=True)
    created_by_user_id: Mapped[str | None] = mapped_column(ForeignKey('users.id'), nullable=True, index=True)
    skill_curriculum_id: Mapped[str | None] = mapped_column(ForeignKey('curriculum_items.id'), nullable=True, index=True)
    indicator_curriculum_id: Mapped[str | None] = mapped_column(ForeignKey('curriculum_items.id'), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(200))
    subject: Mapped[str] = mapped_column(String(100))
    grade: Mapped[str] = mapped_column(String(100))
    area: Mapped[str] = mapped_column(String(100), default='')
    academic_year: Mapped[str] = mapped_column(String(40), default='2026-2027')
    trimester: Mapped[str] = mapped_column(String(40), default='PRIMER TRIMESTRE')
    unit_number: Mapped[str] = mapped_column(String(30), default='1')
    unit_title: Mapped[str] = mapped_column(String(200), default='Unidad didáctica')
    weeks: Mapped[int] = mapped_column(Integer, default=8)
    learning_objective: Mapped[str] = mapped_column(Text, default='')
    methodology: Mapped[str] = mapped_column(String(30), default='ERCA')
    status: Mapped[PlanningStatus] = mapped_column(SqlEnum(PlanningStatus), default=PlanningStatus.draft)
    indicator: Mapped[str] = mapped_column(Text)
    skill: Mapped[str] = mapped_column(Text)
    competency_symbol: Mapped[str | None] = mapped_column(String(60), nullable=True)
    insertion_symbol: Mapped[str | None] = mapped_column(String(60), nullable=True)
    strategies: Mapped[str] = mapped_column(Text)
    resources: Mapped[str] = mapped_column(Text)
    assessment: Mapped[str] = mapped_column(Text)
    dua_representation: Mapped[str] = mapped_column(String(20), default='verde')
    dua_action_expression: Mapped[str] = mapped_column(String(20), default='verde')
    dua_engagement: Mapped[str] = mapped_column(String(20), default='verde')
    quality_score: Mapped[int] = mapped_column(Integer, default=0)
    lifecycle_version: Mapped[int] = mapped_column(Integer, default=0)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    locked_by_user_id: Mapped[str | None] = mapped_column(ForeignKey('users.id'), nullable=True, index=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    archived_from_status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    teacher: Mapped[Teacher] = relationship(back_populates='plannings')
    transitions: Mapped[list['PlanningTransition']] = relationship(back_populates='planning', cascade='all, delete-orphan')


class PlanningTransition(Base):
    __tablename__ = 'planning_transitions'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    planning_id: Mapped[str] = mapped_column(ForeignKey('plannings.id'), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    from_status: Mapped[PlanningStatus] = mapped_column(SqlEnum(PlanningStatus))
    to_status: Mapped[PlanningStatus] = mapped_column(SqlEnum(PlanningStatus))
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    action_code: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    lifecycle_version: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    planning: Mapped[Planning] = relationship(back_populates='transitions')



class PlanningVersion(Base):
    __tablename__ = 'planning_versions'
    __table_args__ = (UniqueConstraint('planning_id', 'version_number', name='uq_planning_version_number'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    planning_id: Mapped[str] = mapped_column(ForeignKey('plannings.id'), index=True)
    version_number: Mapped[int] = mapped_column(Integer)
    snapshot_json: Mapped[str] = mapped_column(Text)
    change_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class PlanningComment(Base):
    __tablename__ = 'planning_comments'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    planning_id: Mapped[str] = mapped_column(ForeignKey('plannings.id'), index=True)
    author_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    body: Mapped[str] = mapped_column(Text)
    is_resolved: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    resolved_by_user_id: Mapped[str | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class PlanningWorkspace(Base):
    __tablename__ = 'planning_workspaces'
    __table_args__ = (UniqueConstraint('planning_id', name='uq_planning_workspace_planning'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    planning_id: Mapped[str] = mapped_column(ForeignKey('plannings.id'), index=True)
    owner_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    active_section: Mapped[str] = mapped_column(String(60), default='general')
    layout_json: Mapped[str] = mapped_column(Text, default='{}')
    autosave_sequence: Mapped[int] = mapped_column(Integer, default=0)
    last_autosaved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class PlanningRecommendationStatus(str, Enum):
    pending = 'pending'
    accepted = 'accepted'
    dismissed = 'dismissed'


class PlanningRecommendation(Base):
    __tablename__ = 'planning_recommendations'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    planning_id: Mapped[str] = mapped_column(ForeignKey('plannings.id'), index=True)
    section: Mapped[str] = mapped_column(String(60), index=True)
    agent_code: Mapped[str] = mapped_column(String(40), default='EA-002')
    title: Mapped[str] = mapped_column(String(180))
    suggestion: Mapped[str] = mapped_column(Text)
    proposed_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[PlanningRecommendationStatus] = mapped_column(SqlEnum(PlanningRecommendationStatus), default=PlanningRecommendationStatus.pending, index=True)
    created_by_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    resolved_by_user_id: Mapped[str | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class PlanningTimelineEvent(Base):
    __tablename__ = 'planning_timeline_events'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    planning_id: Mapped[str] = mapped_column(ForeignKey('plannings.id'), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    event_type: Mapped[str] = mapped_column(String(80), index=True)
    section: Mapped[str | None] = mapped_column(String(60), nullable=True)
    description: Mapped[str] = mapped_column(Text)
    metadata_json: Mapped[str] = mapped_column(Text, default='{}')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)


class EvaluationInstrument(Base):
    __tablename__ = 'evaluation_instruments'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    planning_id: Mapped[str] = mapped_column(ForeignKey('plannings.id'), index=True)
    name: Mapped[str] = mapped_column(String(180))
    instrument_type: Mapped[str] = mapped_column(String(50), default='rubric')
    instructions: Mapped[str] = mapped_column(Text, default='')
    criteria_json: Mapped[str] = mapped_column(Text, default='[]')
    max_score: Mapped[float] = mapped_column(Float, default=10.0)
    created_by_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)



class WorkflowRoundStatus(str, Enum):
    pending = 'pending'
    in_review = 'in_review'
    changes_requested = 'changes_requested'
    completed = 'completed'
    cancelled = 'cancelled'


class WorkflowObservationStatus(str, Enum):
    open = 'open'
    in_progress = 'in_progress'
    corrected = 'corrected'
    accepted = 'accepted'
    rejected = 'rejected'
    closed = 'closed'


class WorkflowPriority(str, Enum):
    low = 'low'
    medium = 'medium'
    high = 'high'
    critical = 'critical'


class WorkflowApprovalStatus(str, Enum):
    pending = 'pending'
    approved = 'approved'
    rejected = 'rejected'
    cancelled = 'cancelled'


class PlanningReviewRound(Base):
    __tablename__ = 'planning_review_rounds'
    __table_args__ = (UniqueConstraint('planning_id', 'round_number', name='uq_planning_review_round'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    planning_id: Mapped[str] = mapped_column(ForeignKey('plannings.id'), index=True)
    round_number: Mapped[int] = mapped_column(Integer)
    reviewer_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    assigned_by_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    status: Mapped[WorkflowRoundStatus] = mapped_column(SqlEnum(WorkflowRoundStatus), default=WorkflowRoundStatus.pending, index=True)
    due_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class PlanningWorkflowObservation(Base):
    __tablename__ = 'planning_workflow_observations'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    review_round_id: Mapped[str] = mapped_column(ForeignKey('planning_review_rounds.id'), index=True)
    planning_version_id: Mapped[str | None] = mapped_column(ForeignKey('planning_versions.id'), nullable=True, index=True)
    author_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    category: Mapped[str] = mapped_column(String(50), default='pedagogical', index=True)
    priority: Mapped[WorkflowPriority] = mapped_column(SqlEnum(WorkflowPriority), default=WorkflowPriority.medium, index=True)
    description: Mapped[str] = mapped_column(Text)
    suggested_correction: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[WorkflowObservationStatus] = mapped_column(SqlEnum(WorkflowObservationStatus), default=WorkflowObservationStatus.open, index=True)
    resolved_by_user_id: Mapped[str | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class PlanningWorkflowApproval(Base):
    __tablename__ = 'planning_workflow_approvals'
    __table_args__ = (UniqueConstraint('planning_id', 'stage_order', name='uq_planning_approval_stage'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    planning_id: Mapped[str] = mapped_column(ForeignKey('plannings.id'), index=True)
    stage_order: Mapped[int] = mapped_column(Integer)
    stage_name: Mapped[str] = mapped_column(String(100))
    approver_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    status: Mapped[WorkflowApprovalStatus] = mapped_column(SqlEnum(WorkflowApprovalStatus), default=WorkflowApprovalStatus.pending, index=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class AcademicPeriodStatus(str, Enum):
    draft = 'draft'
    active = 'active'
    closed = 'closed'


class EnrollmentStatus(str, Enum):
    active = 'active'
    transferred = 'transferred'
    withdrawn = 'withdrawn'
    completed = 'completed'


class AttendanceStatus(str, Enum):
    present = 'present'
    absent = 'absent'
    late = 'late'
    excused = 'excused'


class AcademicPeriod(Base):
    __tablename__ = 'academic_periods'
    __table_args__ = (UniqueConstraint('institution_id', 'name', name='uq_period_institution_name'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    name: Mapped[str] = mapped_column(String(120), index=True)
    start_date: Mapped[datetime] = mapped_column(DateTime)
    end_date: Mapped[datetime] = mapped_column(DateTime)
    status: Mapped[AcademicPeriodStatus] = mapped_column(SqlEnum(AcademicPeriodStatus), default=AcademicPeriodStatus.draft)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class CourseGroup(Base):
    __tablename__ = 'course_groups'
    __table_args__ = (UniqueConstraint('institution_id', 'academic_period_id', 'grade', 'parallel', 'shift', name='uq_course_group'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    academic_period_id: Mapped[str] = mapped_column(ForeignKey('academic_periods.id'), index=True)
    grade: Mapped[str] = mapped_column(String(100), index=True)
    parallel: Mapped[str] = mapped_column(String(20), default='A')
    shift: Mapped[str] = mapped_column(String(40), default='Matutina')
    level: Mapped[str] = mapped_column(String(100), default='EGB')
    tutor_teacher_id: Mapped[str | None] = mapped_column(ForeignKey('teachers.id'), nullable=True, index=True)
    capacity: Mapped[int] = mapped_column(Integer, default=40)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Student(Base):
    __tablename__ = 'students'
    __table_args__ = (UniqueConstraint('institution_id', 'identification', name='uq_student_identification'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    identification: Mapped[str] = mapped_column(String(40), index=True)
    full_name: Mapped[str] = mapped_column(String(180), index=True)
    email: Mapped[str | None] = mapped_column(String(160), nullable=True)
    birth_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    guardian_name: Mapped[str | None] = mapped_column(String(180), nullable=True)
    guardian_phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    has_educational_support_needs: Mapped[bool] = mapped_column(Boolean, default=False)
    adaptation_grade: Mapped[str | None] = mapped_column(String(40), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    access_expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    job_title: Mapped[str | None] = mapped_column(String(120), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Enrollment(Base):
    __tablename__ = 'enrollments'
    __table_args__ = (UniqueConstraint('student_id', 'course_group_id', name='uq_student_course_enrollment'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    student_id: Mapped[str] = mapped_column(ForeignKey('students.id'), index=True)
    course_group_id: Mapped[str] = mapped_column(ForeignKey('course_groups.id'), index=True)
    enrollment_date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    status: Mapped[EnrollmentStatus] = mapped_column(SqlEnum(EnrollmentStatus), default=EnrollmentStatus.active)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class AttendanceSession(Base):
    __tablename__ = 'attendance_sessions'
    __table_args__ = (UniqueConstraint('course_group_id', 'session_date', 'subject', name='uq_attendance_session'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    course_group_id: Mapped[str] = mapped_column(ForeignKey('course_groups.id'), index=True)
    teacher_id: Mapped[str | None] = mapped_column(ForeignKey('teachers.id'), nullable=True, index=True)
    subject: Mapped[str] = mapped_column(String(100), default='General')
    session_date: Mapped[datetime] = mapped_column(DateTime, index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class AttendanceRecord(Base):
    __tablename__ = 'attendance_records'
    __table_args__ = (UniqueConstraint('attendance_session_id', 'student_id', name='uq_attendance_record'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    attendance_session_id: Mapped[str] = mapped_column(ForeignKey('attendance_sessions.id'), index=True)
    student_id: Mapped[str] = mapped_column(ForeignKey('students.id'), index=True)
    status: Mapped[AttendanceStatus] = mapped_column(SqlEnum(AttendanceStatus), default=AttendanceStatus.present)
    observation: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class GradeCategory(Base):
    __tablename__ = 'grade_categories'
    __table_args__ = (UniqueConstraint('institution_id', 'academic_period_id', 'name', name='uq_grade_category'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    academic_period_id: Mapped[str] = mapped_column(ForeignKey('academic_periods.id'), index=True)
    name: Mapped[str] = mapped_column(String(120))
    weight: Mapped[int] = mapped_column(Integer, default=100)
    maximum_score: Mapped[int] = mapped_column(Integer, default=10)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class GradeEntry(Base):
    __tablename__ = 'grade_entries'
    __table_args__ = (UniqueConstraint('student_id', 'course_group_id', 'grade_category_id', 'subject', 'activity_name', name='uq_grade_entry'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    student_id: Mapped[str] = mapped_column(ForeignKey('students.id'), index=True)
    course_group_id: Mapped[str] = mapped_column(ForeignKey('course_groups.id'), index=True)
    grade_category_id: Mapped[str] = mapped_column(ForeignKey('grade_categories.id'), index=True)
    teacher_id: Mapped[str | None] = mapped_column(ForeignKey('teachers.id'), nullable=True, index=True)
    subject: Mapped[str] = mapped_column(String(100), index=True)
    activity_name: Mapped[str] = mapped_column(String(180))
    score: Mapped[str] = mapped_column(String(20))
    observation: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class AcademicYearStatus(str, Enum):
    draft = 'draft'
    active = 'active'
    closed = 'closed'
    archived = 'archived'


class AcademicStageType(str, Enum):
    term = 'term'
    partial = 'partial'


class AcademicYear(Base):
    __tablename__ = 'academic_years'
    __table_args__ = (UniqueConstraint('institution_id', 'code', name='uq_academic_year_code'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    code: Mapped[str] = mapped_column(String(40), index=True)
    name: Mapped[str] = mapped_column(String(120))
    start_date: Mapped[datetime] = mapped_column(DateTime)
    end_date: Mapped[datetime] = mapped_column(DateTime)
    country_pack: Mapped[str] = mapped_column(String(80), default='EC-PUBLIC-2026')
    status: Mapped[AcademicYearStatus] = mapped_column(SqlEnum(AcademicYearStatus), default=AcademicYearStatus.draft)
    instructional_days_target: Mapped[int] = mapped_column(Integer, default=200)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AcademicStage(Base):
    __tablename__ = 'academic_stages'
    __table_args__ = (UniqueConstraint('academic_year_id', 'stage_type', 'sequence', name='uq_academic_stage_sequence'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    academic_year_id: Mapped[str] = mapped_column(ForeignKey('academic_years.id'), index=True)
    parent_stage_id: Mapped[str | None] = mapped_column(ForeignKey('academic_stages.id'), nullable=True, index=True)
    stage_type: Mapped[AcademicStageType] = mapped_column(SqlEnum(AcademicStageType))
    name: Mapped[str] = mapped_column(String(120))
    sequence: Mapped[int] = mapped_column(Integer)
    start_date: Mapped[datetime] = mapped_column(DateTime)
    end_date: Mapped[datetime] = mapped_column(DateTime)
    weight: Mapped[int] = mapped_column(Integer, default=100)
    is_closed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class AcademicWeek(Base):
    __tablename__ = 'academic_weeks'
    __table_args__ = (UniqueConstraint('academic_year_id', 'number', name='uq_academic_week_number'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    academic_year_id: Mapped[str] = mapped_column(ForeignKey('academic_years.id'), index=True)
    stage_id: Mapped[str | None] = mapped_column(ForeignKey('academic_stages.id'), nullable=True, index=True)
    number: Mapped[int] = mapped_column(Integer)
    start_date: Mapped[datetime] = mapped_column(DateTime)
    end_date: Mapped[datetime] = mapped_column(DateTime)
    instructional_days: Mapped[int] = mapped_column(Integer, default=5)
    label: Mapped[str] = mapped_column(String(120), default='Semana académica')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class AcademicCalendarEvent(Base):
    __tablename__ = 'academic_calendar_events'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    academic_year_id: Mapped[str] = mapped_column(ForeignKey('academic_years.id'), index=True)
    title: Mapped[str] = mapped_column(String(180))
    event_type: Mapped[str] = mapped_column(String(50), default='institutional')
    start_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    end_at: Mapped[datetime] = mapped_column(DateTime)
    is_instructional: Mapped[bool] = mapped_column(Boolean, default=False)
    source: Mapped[str] = mapped_column(String(120), default='institution')
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class AcademicDomainEvent(Base):
    __tablename__ = 'academic_domain_events'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    aggregate_type: Mapped[str] = mapped_column(String(80), index=True)
    aggregate_id: Mapped[str] = mapped_column(String(36), index=True)
    event_name: Mapped[str] = mapped_column(String(120), index=True)
    payload: Mapped[str] = mapped_column(Text, default='{}')
    actor_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)


class StructureStatus(str, Enum):
    active = 'active'
    inactive = 'inactive'


class Campus(Base):
    __tablename__ = 'campuses'
    __table_args__ = (UniqueConstraint('institution_id', 'code', name='uq_campus_code'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    code: Mapped[str] = mapped_column(String(40), index=True)
    name: Mapped[str] = mapped_column(String(160))
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[StructureStatus] = mapped_column(SqlEnum(StructureStatus), default=StructureStatus.active)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class AcademicShift(Base):
    __tablename__ = 'academic_shifts'
    __table_args__ = (UniqueConstraint('institution_id', 'code', name='uq_shift_code'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    code: Mapped[str] = mapped_column(String(40), index=True)
    name: Mapped[str] = mapped_column(String(100))
    start_time: Mapped[str] = mapped_column(String(5), default='07:00')
    end_time: Mapped[str] = mapped_column(String(5), default='13:00')
    status: Mapped[StructureStatus] = mapped_column(SqlEnum(StructureStatus), default=StructureStatus.active)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class EducationLevel(Base):
    __tablename__ = 'education_levels'
    __table_args__ = (UniqueConstraint('institution_id', 'code', name='uq_education_level_code'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    parent_id: Mapped[str | None] = mapped_column(ForeignKey('education_levels.id'), nullable=True, index=True)
    code: Mapped[str] = mapped_column(String(50), index=True)
    name: Mapped[str] = mapped_column(String(140))
    sequence: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[StructureStatus] = mapped_column(SqlEnum(StructureStatus), default=StructureStatus.active)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class GradeDefinition(Base):
    __tablename__ = 'grade_definitions'
    __table_args__ = (UniqueConstraint('institution_id', 'code', name='uq_grade_definition_code'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    education_level_id: Mapped[str] = mapped_column(ForeignKey('education_levels.id'), index=True)
    code: Mapped[str] = mapped_column(String(50), index=True)
    name: Mapped[str] = mapped_column(String(140))
    sequence: Mapped[int] = mapped_column(Integer, default=1)
    minimum_age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    maximum_age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[StructureStatus] = mapped_column(SqlEnum(StructureStatus), default=StructureStatus.active)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class LearningSpace(Base):
    __tablename__ = 'learning_spaces'
    __table_args__ = (UniqueConstraint('campus_id', 'code', name='uq_learning_space_code'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    campus_id: Mapped[str] = mapped_column(ForeignKey('campuses.id'), index=True)
    code: Mapped[str] = mapped_column(String(50), index=True)
    name: Mapped[str] = mapped_column(String(140))
    space_type: Mapped[str] = mapped_column(String(50), default='classroom')
    capacity: Mapped[int] = mapped_column(Integer, default=40)
    is_accessible: Mapped[bool] = mapped_column(Boolean, default=True)
    status: Mapped[StructureStatus] = mapped_column(SqlEnum(StructureStatus), default=StructureStatus.active)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ClassSection(Base):
    __tablename__ = 'class_sections'
    __table_args__ = (UniqueConstraint('institution_id', 'academic_year_id', 'grade_definition_id', 'parallel', 'shift_id', name='uq_class_section'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    academic_year_id: Mapped[str] = mapped_column(ForeignKey('academic_years.id'), index=True)
    grade_definition_id: Mapped[str] = mapped_column(ForeignKey('grade_definitions.id'), index=True)
    campus_id: Mapped[str] = mapped_column(ForeignKey('campuses.id'), index=True)
    shift_id: Mapped[str] = mapped_column(ForeignKey('academic_shifts.id'), index=True)
    learning_space_id: Mapped[str | None] = mapped_column(ForeignKey('learning_spaces.id'), nullable=True, index=True)
    parallel: Mapped[str] = mapped_column(String(20), default='A')
    modality: Mapped[str] = mapped_column(String(40), default='presencial')
    capacity: Mapped[int] = mapped_column(Integer, default=40)
    tutor_teacher_id: Mapped[str | None] = mapped_column(ForeignKey('teachers.id'), nullable=True, index=True)
    status: Mapped[StructureStatus] = mapped_column(SqlEnum(StructureStatus), default=StructureStatus.active)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class WorkloadType(str, Enum):
    teaching = 'teaching'
    administrative = 'administrative'
    tutoring = 'tutoring'
    committee = 'committee'
    extracurricular = 'extracurricular'


class AssignmentStatus(str, Enum):
    draft = 'draft'
    active = 'active'
    suspended = 'suspended'
    closed = 'closed'


class InstitutionalSubject(Base):
    __tablename__ = 'institutional_subjects'
    __table_args__ = (UniqueConstraint('institution_id', 'code', name='uq_institutional_subject_code'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    code: Mapped[str] = mapped_column(String(50), index=True)
    name: Mapped[str] = mapped_column(String(140))
    area: Mapped[str] = mapped_column(String(120), default='General')
    weekly_hours_default: Mapped[int] = mapped_column(Integer, default=4)
    requires_special_space: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[StructureStatus] = mapped_column(SqlEnum(StructureStatus), default=StructureStatus.active)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class WorkloadPolicy(Base):
    __tablename__ = 'workload_policies'
    __table_args__ = (UniqueConstraint('institution_id', 'academic_year_id', name='uq_workload_policy_year'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    academic_year_id: Mapped[str] = mapped_column(ForeignKey('academic_years.id'), index=True)
    country_pack: Mapped[str] = mapped_column(String(80), default='EC-PUBLIC-2026')
    max_weekly_hours: Mapped[int] = mapped_column(Integer, default=40)
    max_teaching_hours: Mapped[int] = mapped_column(Integer, default=30)
    min_planning_hours: Mapped[int] = mapped_column(Integer, default=2)
    max_consecutive_teaching_hours: Mapped[int] = mapped_column(Integer, default=4)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class TeacherAssignment(Base):
    __tablename__ = 'teacher_assignments'
    __table_args__ = (UniqueConstraint('institution_id', 'academic_year_id', 'teacher_id', 'class_section_id', 'subject_id', name='uq_teacher_assignment'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    academic_year_id: Mapped[str] = mapped_column(ForeignKey('academic_years.id'), index=True)
    teacher_id: Mapped[str] = mapped_column(ForeignKey('teachers.id'), index=True)
    class_section_id: Mapped[str] = mapped_column(ForeignKey('class_sections.id'), index=True)
    subject_id: Mapped[str] = mapped_column(ForeignKey('institutional_subjects.id'), index=True)
    weekly_hours: Mapped[int] = mapped_column(Integer, default=4)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=True)
    status: Mapped[AssignmentStatus] = mapped_column(SqlEnum(AssignmentStatus), default=AssignmentStatus.active)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class TeacherDuty(Base):
    __tablename__ = 'teacher_duties'
    __table_args__ = (UniqueConstraint('institution_id', 'academic_year_id', 'teacher_id', 'duty_type', 'name', name='uq_teacher_duty'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    academic_year_id: Mapped[str] = mapped_column(ForeignKey('academic_years.id'), index=True)
    teacher_id: Mapped[str] = mapped_column(ForeignKey('teachers.id'), index=True)
    duty_type: Mapped[WorkloadType] = mapped_column(SqlEnum(WorkloadType))
    name: Mapped[str] = mapped_column(String(160))
    weekly_hours: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[AssignmentStatus] = mapped_column(SqlEnum(AssignmentStatus), default=AssignmentStatus.active)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class ScheduleStatus(str, Enum):
    draft = 'draft'
    generated = 'generated'
    published = 'published'
    archived = 'archived'


class AvailabilityType(str, Enum):
    available = 'available'
    unavailable = 'unavailable'
    preferred = 'preferred'


class TimeBlock(Base):
    __tablename__ = 'time_blocks'
    __table_args__ = (UniqueConstraint('institution_id','academic_year_id','shift_id','weekday','sequence',name='uq_time_block'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    academic_year_id: Mapped[str] = mapped_column(ForeignKey('academic_years.id'), index=True)
    shift_id: Mapped[str] = mapped_column(ForeignKey('academic_shifts.id'), index=True)
    weekday: Mapped[int] = mapped_column(Integer, index=True)
    sequence: Mapped[int] = mapped_column(Integer)
    start_time: Mapped[str] = mapped_column(String(5))
    end_time: Mapped[str] = mapped_column(String(5))
    is_break: Mapped[bool] = mapped_column(Boolean, default=False)
    label: Mapped[str] = mapped_column(String(80), default='Bloque')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class TeacherAvailability(Base):
    __tablename__ = 'teacher_availability'
    __table_args__ = (UniqueConstraint('teacher_id','time_block_id',name='uq_teacher_availability'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    academic_year_id: Mapped[str] = mapped_column(ForeignKey('academic_years.id'), index=True)
    teacher_id: Mapped[str] = mapped_column(ForeignKey('teachers.id'), index=True)
    time_block_id: Mapped[str] = mapped_column(ForeignKey('time_blocks.id'), index=True)
    availability_type: Mapped[AvailabilityType] = mapped_column(SqlEnum(AvailabilityType), default=AvailabilityType.available)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ScheduleVersion(Base):
    __tablename__ = 'schedule_versions'
    __table_args__ = (UniqueConstraint('institution_id','academic_year_id','version_number',name='uq_schedule_version'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    academic_year_id: Mapped[str] = mapped_column(ForeignKey('academic_years.id'), index=True)
    name: Mapped[str] = mapped_column(String(140), default='Horario institucional')
    version_number: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[ScheduleStatus] = mapped_column(SqlEnum(ScheduleStatus), default=ScheduleStatus.draft)
    generated_by: Mapped[str] = mapped_column(String(40), default='manual')
    quality_score: Mapped[int] = mapped_column(Integer, default=0)
    conflicts_count: Mapped[int] = mapped_column(Integer, default=0)
    created_by_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    published_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class ScheduledLesson(Base):
    __tablename__ = 'scheduled_lessons'
    __table_args__ = (
        UniqueConstraint('schedule_version_id','teacher_id','time_block_id',name='uq_schedule_teacher_slot'),
        UniqueConstraint('schedule_version_id','class_section_id','time_block_id',name='uq_schedule_section_slot'),
        UniqueConstraint('schedule_version_id','learning_space_id','time_block_id',name='uq_schedule_space_slot'),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    schedule_version_id: Mapped[str] = mapped_column(ForeignKey('schedule_versions.id'), index=True)
    teacher_assignment_id: Mapped[str] = mapped_column(ForeignKey('teacher_assignments.id'), index=True)
    teacher_id: Mapped[str] = mapped_column(ForeignKey('teachers.id'), index=True)
    class_section_id: Mapped[str] = mapped_column(ForeignKey('class_sections.id'), index=True)
    subject_id: Mapped[str] = mapped_column(ForeignKey('institutional_subjects.id'), index=True)
    time_block_id: Mapped[str] = mapped_column(ForeignKey('time_blocks.id'), index=True)
    learning_space_id: Mapped[str | None] = mapped_column(ForeignKey('learning_spaces.id'), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class AttendanceSessionStatus(str, Enum):
    open = 'open'
    closed = 'closed'
    cancelled = 'cancelled'

class JustificationStatus(str, Enum):
    pending = 'pending'
    approved = 'approved'
    rejected = 'rejected'

class AlertSeverity(str, Enum):
    low = 'low'
    medium = 'medium'
    high = 'high'
    critical = 'critical'

class SectionEnrollment(Base):
    __tablename__ = 'section_enrollments'
    __table_args__ = (UniqueConstraint('institution_id','academic_year_id','student_id','class_section_id',name='uq_section_enrollment'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    academic_year_id: Mapped[str] = mapped_column(ForeignKey('academic_years.id'), index=True)
    student_id: Mapped[str] = mapped_column(ForeignKey('students.id'), index=True)
    class_section_id: Mapped[str] = mapped_column(ForeignKey('class_sections.id'), index=True)
    status: Mapped[EnrollmentStatus] = mapped_column(SqlEnum(EnrollmentStatus), default=EnrollmentStatus.active)
    enrolled_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class ClassAttendanceSession(Base):
    __tablename__ = 'class_attendance_sessions'
    __table_args__ = (UniqueConstraint('institution_id','scheduled_lesson_id','session_date',name='uq_class_attendance_session'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    academic_year_id: Mapped[str] = mapped_column(ForeignKey('academic_years.id'), index=True)
    scheduled_lesson_id: Mapped[str] = mapped_column(ForeignKey('scheduled_lessons.id'), index=True)
    class_section_id: Mapped[str] = mapped_column(ForeignKey('class_sections.id'), index=True)
    subject_id: Mapped[str] = mapped_column(ForeignKey('institutional_subjects.id'), index=True)
    teacher_id: Mapped[str] = mapped_column(ForeignKey('teachers.id'), index=True)
    time_block_id: Mapped[str] = mapped_column(ForeignKey('time_blocks.id'), index=True)
    session_date: Mapped[datetime] = mapped_column(DateTime, index=True)
    status: Mapped[AttendanceSessionStatus] = mapped_column(SqlEnum(AttendanceSessionStatus), default=AttendanceSessionStatus.open)
    opened_by_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    opened_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

class ClassAttendanceRecord(Base):
    __tablename__ = 'class_attendance_records'
    __table_args__ = (UniqueConstraint('session_id','student_id',name='uq_class_attendance_record'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    session_id: Mapped[str] = mapped_column(ForeignKey('class_attendance_sessions.id'), index=True)
    student_id: Mapped[str] = mapped_column(ForeignKey('students.id'), index=True)
    status: Mapped[AttendanceStatus] = mapped_column(SqlEnum(AttendanceStatus), default=AttendanceStatus.present)
    minutes_late: Mapped[int] = mapped_column(Integer, default=0)
    observation: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_by_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class AttendanceJustification(Base):
    __tablename__ = 'attendance_justifications'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    attendance_record_id: Mapped[str] = mapped_column(ForeignKey('class_attendance_records.id'), unique=True, index=True)
    reason: Mapped[str] = mapped_column(Text)
    evidence_reference: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[JustificationStatus] = mapped_column(SqlEnum(JustificationStatus), default=JustificationStatus.pending)
    requested_by_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    reviewed_by_user_id: Mapped[str | None] = mapped_column(ForeignKey('users.id'), nullable=True, index=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class AttendanceAlert(Base):
    __tablename__ = 'attendance_alerts'
    __table_args__ = (UniqueConstraint('institution_id','academic_year_id','student_id','alert_type',name='uq_attendance_alert'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    academic_year_id: Mapped[str] = mapped_column(ForeignKey('academic_years.id'), index=True)
    student_id: Mapped[str] = mapped_column(ForeignKey('students.id'), index=True)
    alert_type: Mapped[str] = mapped_column(String(60), default='low_attendance')
    severity: Mapped[AlertSeverity] = mapped_column(SqlEnum(AlertSeverity), default=AlertSeverity.medium)
    attendance_rate: Mapped[int] = mapped_column(Integer, default=100)
    message: Mapped[str] = mapped_column(Text)
    is_resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class AssessmentStatus(str, Enum):
    draft = 'draft'
    published = 'published'
    closed = 'closed'
    archived = 'archived'

class GradebookCategory(Base):
    __tablename__ = 'gradebook_categories'
    __table_args__ = (UniqueConstraint('institution_id','academic_year_id','academic_stage_id','class_section_id','subject_id','name',name='uq_gradebook_category'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    academic_year_id: Mapped[str] = mapped_column(ForeignKey('academic_years.id'), index=True)
    academic_stage_id: Mapped[str | None] = mapped_column(ForeignKey('academic_stages.id'), nullable=True, index=True)
    class_section_id: Mapped[str] = mapped_column(ForeignKey('class_sections.id'), index=True)
    subject_id: Mapped[str] = mapped_column(ForeignKey('institutional_subjects.id'), index=True)
    name: Mapped[str] = mapped_column(String(120))
    weight: Mapped[float] = mapped_column(Float, default=100.0)
    maximum_score: Mapped[float] = mapped_column(Float, default=10.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class AssessmentActivity(Base):
    __tablename__ = 'assessment_activities'
    __table_args__ = (UniqueConstraint('institution_id','gradebook_category_id','name',name='uq_assessment_activity'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    gradebook_category_id: Mapped[str] = mapped_column(ForeignKey('gradebook_categories.id'), index=True)
    teacher_assignment_id: Mapped[str] = mapped_column(ForeignKey('teacher_assignments.id'), index=True)
    planning_id: Mapped[str | None] = mapped_column(ForeignKey('plannings.id'), nullable=True, index=True)
    curriculum_item_id: Mapped[str | None] = mapped_column(ForeignKey('curriculum_items.id'), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(180))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    activity_date: Mapped[datetime] = mapped_column(DateTime, index=True)
    maximum_score: Mapped[float] = mapped_column(Float, default=10.0)
    weight: Mapped[float] = mapped_column(Float, default=1.0)
    status: Mapped[AssessmentStatus] = mapped_column(SqlEnum(AssessmentStatus), default=AssessmentStatus.draft)
    created_by_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class AssessmentScore(Base):
    __tablename__ = 'assessment_scores'
    __table_args__ = (UniqueConstraint('assessment_activity_id','student_id',name='uq_assessment_score'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    assessment_activity_id: Mapped[str] = mapped_column(ForeignKey('assessment_activities.id'), index=True)
    student_id: Mapped[str] = mapped_column(ForeignKey('students.id'), index=True)
    score: Mapped[float] = mapped_column(Float)
    observation: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_recovery: Mapped[bool] = mapped_column(Boolean, default=False)
    recorded_by_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class PerformanceAlert(Base):
    __tablename__ = 'performance_alerts'
    __table_args__ = (UniqueConstraint('institution_id','academic_year_id','student_id','class_section_id','subject_id','alert_type',name='uq_performance_alert'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    academic_year_id: Mapped[str] = mapped_column(ForeignKey('academic_years.id'), index=True)
    student_id: Mapped[str] = mapped_column(ForeignKey('students.id'), index=True)
    class_section_id: Mapped[str] = mapped_column(ForeignKey('class_sections.id'), index=True)
    subject_id: Mapped[str] = mapped_column(ForeignKey('institutional_subjects.id'), index=True)
    alert_type: Mapped[str] = mapped_column(String(60), default='low_performance')
    severity: Mapped[AlertSeverity] = mapped_column(SqlEnum(AlertSeverity), default=AlertSeverity.medium)
    average_score: Mapped[float] = mapped_column(Float, default=0.0)
    message: Mapped[str] = mapped_column(Text)
    is_resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class ProgressionDecision(str, Enum):
    pending = 'pending'
    promoted = 'promoted'
    recovery = 'recovery'
    supplementary = 'supplementary'
    retained = 'retained'
    graduated = 'graduated'

class ProgressionStatus(str, Enum):
    draft = 'draft'
    calculated = 'calculated'
    approved = 'approved'
    published = 'published'
    archived = 'archived'

class ProgressionPolicy(Base):
    __tablename__ = 'progression_policies'
    __table_args__ = (UniqueConstraint('institution_id','academic_year_id',name='uq_progression_policy_year'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    academic_year_id: Mapped[str] = mapped_column(ForeignKey('academic_years.id'), index=True)
    passing_score: Mapped[float] = mapped_column(Float, default=7.0)
    recovery_score: Mapped[float] = mapped_column(Float, default=4.0)
    minimum_attendance_rate: Mapped[int] = mapped_column(Integer, default=80)
    maximum_failed_subjects: Mapped[int] = mapped_column(Integer, default=2)
    country_pack: Mapped[str] = mapped_column(String(80), default='EC-BASE')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class AcademicProgressionRecord(Base):
    __tablename__ = 'academic_progression_records'
    __table_args__ = (UniqueConstraint('institution_id','academic_year_id','student_id','class_section_id',name='uq_progression_record'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    academic_year_id: Mapped[str] = mapped_column(ForeignKey('academic_years.id'), index=True)
    student_id: Mapped[str] = mapped_column(ForeignKey('students.id'), index=True)
    class_section_id: Mapped[str] = mapped_column(ForeignKey('class_sections.id'), index=True)
    final_average: Mapped[float] = mapped_column(Float, default=0.0)
    attendance_rate: Mapped[int] = mapped_column(Integer, default=100)
    failed_subjects: Mapped[int] = mapped_column(Integer, default=0)
    decision: Mapped[ProgressionDecision] = mapped_column(SqlEnum(ProgressionDecision), default=ProgressionDecision.pending)
    status: Mapped[ProgressionStatus] = mapped_column(SqlEnum(ProgressionStatus), default=ProgressionStatus.draft)
    observations: Mapped[str | None] = mapped_column(Text, nullable=True)
    calculated_by_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    calculated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    approved_by_user_id: Mapped[str | None] = mapped_column(ForeignKey('users.id'), nullable=True, index=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

class AcademicHistoryEntry(Base):
    __tablename__ = 'academic_history_entries'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    student_id: Mapped[str] = mapped_column(ForeignKey('students.id'), index=True)
    academic_year_id: Mapped[str] = mapped_column(ForeignKey('academic_years.id'), index=True)
    class_section_id: Mapped[str] = mapped_column(ForeignKey('class_sections.id'), index=True)
    event_type: Mapped[str] = mapped_column(String(80), default='progression')
    description: Mapped[str] = mapped_column(Text)
    final_average: Mapped[float] = mapped_column(Float, default=0.0)
    attendance_rate: Mapped[int] = mapped_column(Integer, default=100)
    decision: Mapped[ProgressionDecision] = mapped_column(SqlEnum(ProgressionDecision))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


# --- EAIOS Foundation v1.8 -------------------------------------------------
class AgentStatus(str, Enum):
    active = 'active'
    inactive = 'inactive'
    deprecated = 'deprecated'

class AISessionStatus(str, Enum):
    open = 'open'
    completed = 'completed'
    failed = 'failed'
    cancelled = 'cancelled'

class AIExecutionStatus(str, Enum):
    queued = 'queued'
    running = 'running'
    completed = 'completed'
    failed = 'failed'

class AgentDefinition(Base):
    __tablename__ = 'ai_agent_definitions'
    __table_args__ = (UniqueConstraint('institution_id','agent_code','version',name='uq_ai_agent_version'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    agent_code: Mapped[str] = mapped_column(String(80), index=True)
    name: Mapped[str] = mapped_column(String(160))
    version: Mapped[str] = mapped_column(String(30), default='1.0.0')
    domain: Mapped[str] = mapped_column(String(80), default='planning', index=True)
    description: Mapped[str] = mapped_column(Text, default='')
    capabilities_json: Mapped[str] = mapped_column(Text, default='[]')
    permissions_json: Mapped[str] = mapped_column(Text, default='[]')
    provider_key: Mapped[str] = mapped_column(String(60), default='mock-deterministic')
    status: Mapped[AgentStatus] = mapped_column(SqlEnum(AgentStatus), default=AgentStatus.active)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class AIToolDefinition(Base):
    __tablename__ = 'ai_tool_definitions'
    __table_args__ = (UniqueConstraint('institution_id','tool_code','version',name='uq_ai_tool_version'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    tool_code: Mapped[str] = mapped_column(String(80), index=True)
    name: Mapped[str] = mapped_column(String(160))
    version: Mapped[str] = mapped_column(String(30), default='1.0.0')
    description: Mapped[str] = mapped_column(Text, default='')
    required_permission: Mapped[str | None] = mapped_column(String(120), nullable=True)
    configuration_json: Mapped[str] = mapped_column(Text, default='{}')
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_by_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class AISession(Base):
    __tablename__ = 'ai_sessions'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    purpose: Mapped[str] = mapped_column(String(160), default='general')
    context_json: Mapped[str] = mapped_column(Text, default='{}')
    status: Mapped[AISessionStatus] = mapped_column(SqlEnum(AISessionStatus), default=AISessionStatus.open)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

class AIExecution(Base):
    __tablename__ = 'ai_executions'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    session_id: Mapped[str] = mapped_column(ForeignKey('ai_sessions.id'), index=True)
    agent_definition_id: Mapped[str] = mapped_column(ForeignKey('ai_agent_definitions.id'), index=True)
    requested_by_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    input_json: Mapped[str] = mapped_column(Text, default='{}')
    output_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[AIExecutionStatus] = mapped_column(SqlEnum(AIExecutionStatus), default=AIExecutionStatus.queued)
    provider_key: Mapped[str] = mapped_column(String(60), default='mock-deterministic')
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tokens_input: Mapped[int] = mapped_column(Integer, default=0)
    tokens_output: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

# --- EduCore Kernel Sprint 1 v1.9 -----------------------------------------
class OrganizationStatus(str, Enum):
    active = 'active'
    inactive = 'inactive'
    suspended = 'suspended'

class UserSessionStatus(str, Enum):
    active = 'active'
    expired = 'expired'
    revoked = 'revoked'

class Organization(Base):
    __tablename__ = 'kernel_organizations'
    __table_args__ = (UniqueConstraint('tax_identifier', name='uq_kernel_organization_tax_identifier'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    legal_name: Mapped[str] = mapped_column(String(180))
    commercial_name: Mapped[str] = mapped_column(String(180))
    tax_identifier: Mapped[str | None] = mapped_column(String(80), nullable=True)
    country: Mapped[str] = mapped_column(String(80), default='Ecuador')
    timezone: Mapped[str] = mapped_column(String(80), default='America/Guayaquil')
    status: Mapped[OrganizationStatus] = mapped_column(SqlEnum(OrganizationStatus), default=OrganizationStatus.active)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class UserSession(Base):
    __tablename__ = 'kernel_user_sessions'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    token_fingerprint: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    device: Mapped[str | None] = mapped_column(String(180), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[UserSessionStatus] = mapped_column(SqlEnum(UserSessionStatus), default=UserSessionStatus.active)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

class PasswordResetToken(Base):
    __tablename__ = 'kernel_password_reset_tokens'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class ConfigurationEntry(Base):
    __tablename__ = 'kernel_configuration_entries'
    __table_args__ = (UniqueConstraint('institution_id','scope','scope_id','key',name='uq_kernel_configuration_scope_key'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    scope: Mapped[str] = mapped_column(String(40), default='institution', index=True)
    scope_id: Mapped[str] = mapped_column(String(80), default='default', index=True)
    key: Mapped[str] = mapped_column(String(160), index=True)
    value_json: Mapped[str] = mapped_column(Text, default='null')
    is_secret: Mapped[bool] = mapped_column(Boolean, default=False)
    version: Mapped[int] = mapped_column(Integer, default=1)
    updated_by_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class KernelAuditEntry(Base):
    __tablename__ = 'kernel_audit_entries'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    user_id: Mapped[str | None] = mapped_column(ForeignKey('users.id'), nullable=True, index=True)
    module: Mapped[str] = mapped_column(String(100), index=True)
    entity_type: Mapped[str] = mapped_column(String(100), index=True)
    entity_id: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(80), index=True)
    before_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    after_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    correlation_id: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

class PlanningValidationRun(Base):
    __tablename__ = 'planning_validation_runs'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    planning_id: Mapped[str] = mapped_column(ForeignKey('plannings.id'), index=True)
    requested_by_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    is_valid: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    score: Mapped[int] = mapped_column(Integer, default=0)
    errors_json: Mapped[str] = mapped_column(Text, default='[]')
    warnings_json: Mapped[str] = mapped_column(Text, default='[]')
    dimensions_json: Mapped[str] = mapped_column(Text, default='{}')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)


class PlanningDomainEvent(Base):
    __tablename__ = 'planning_domain_events'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    institution_id: Mapped[str] = mapped_column(ForeignKey('institutions.id'), index=True)
    planning_id: Mapped[str] = mapped_column(ForeignKey('plannings.id'), index=True)
    actor_user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    event_name: Mapped[str] = mapped_column(String(100), index=True)
    aggregate_version: Mapped[int] = mapped_column(Integer, default=1)
    payload_json: Mapped[str] = mapped_column(Text, default='{}')
    correlation_id: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from app.models.entities import PlanningStatus, UserRole, InstitutionStatus, OrganizationStatus, StructureStatus, PlanningRecommendationStatus


class InstitutionCreate(BaseModel):
    organization_id: str | None = None
    code: str | None = Field(default=None, max_length=60)
    name: str = Field(min_length=3, max_length=160)
    legal_name: str | None = Field(default=None, max_length=180)
    tax_identifier: str | None = Field(default=None, max_length=80)
    country: str = 'Ecuador'
    province: str | None = None
    city: str | None = None
    address: str | None = None
    phone: str | None = None
    email: EmailStr | None = None
    website: str | None = None
    logo_url: str | None = None
    timezone: str = 'America/Guayaquil'
    language: str = 'es'
    country_pack: str = 'EC'
    planning_methodology: str = 'ERCA'

class InstitutionUpdate(BaseModel):
    organization_id: str | None = None
    code: str | None = None
    name: str | None = Field(default=None, min_length=3, max_length=160)
    legal_name: str | None = None
    tax_identifier: str | None = None
    country: str | None = None
    province: str | None = None
    city: str | None = None
    address: str | None = None
    phone: str | None = None
    email: EmailStr | None = None
    website: str | None = None
    logo_url: str | None = None
    timezone: str | None = None
    language: str | None = None
    country_pack: str | None = None
    planning_methodology: str | None = None
    status: InstitutionStatus | None = None

class InstitutionOut(InstitutionCreate):
    id: str
    status: InstitutionStatus
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)

class InstitutionContactCreate(BaseModel):
    full_name: str = Field(min_length=3, max_length=160)
    position: str = 'Responsable institucional'
    email: EmailStr | None = None
    phone: str | None = None
    is_primary: bool = False

class InstitutionContactOut(InstitutionContactCreate):
    id: str
    institution_id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class CampusManagementCreate(BaseModel):
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=3, max_length=160)
    address: str | None = None
    city: str | None = None

class CampusManagementUpdate(BaseModel):
    code: str | None = None
    name: str | None = None
    address: str | None = None
    city: str | None = None
    status: StructureStatus | None = None

class InstitutionManagementSummary(BaseModel):
    organizations: int
    institutions: int
    active_institutions: int
    campuses: int
    contacts: int


class BootstrapCreate(BaseModel):
    institution_name: str
    admin_name: str
    admin_email: EmailStr
    password: str = Field(min_length=8)
    methodology: str = 'ERCA'


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = 'bearer'


class UserCreate(BaseModel):
    full_name: str = Field(min_length=3, max_length=160)
    email: EmailStr
    password: str = Field(min_length=8)
    role: UserRole = UserRole.teacher


class UserUpdate(BaseModel):
    full_name: str | None = None
    role: UserRole | None = None
    is_active: bool | None = None
    access_expires_at: datetime | None = None
    job_title: str | None = None
    phone: str | None = None
    password: str | None = Field(default=None, min_length=8)


class UserOut(BaseModel):
    id: str
    institution_id: str
    full_name: str
    email: EmailStr
    role: UserRole
    is_active: bool
    access_expires_at: datetime | None = None
    job_title: str | None = None
    phone: str | None = None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class TeacherCreate(BaseModel):
    institution_id: str
    full_name: str = Field(min_length=3, max_length=160)
    email: EmailStr
    specialty: str = 'General'


class TeacherOut(TeacherCreate):
    id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class BulkTeacherResult(BaseModel):
    imported: int
    skipped: int
    errors: list[str]


class PlanningTemplateCreate(BaseModel):
    name: str = 'Formato institucional'
    header_text: str = 'PLANIFICACIÓN MICROCURRICULAR'
    institutional_motto: str | None = None
    academic_year_label: str = 'AÑO LECTIVO'
    indicator_header: str = 'INDICADORES DE EVALUACIÓN'
    skill_header: str = 'DESTREZA CON CRITERIO DE DESEMPEÑO'
    strategies_header: str = 'ESTRATEGIAS METODOLÓGICAS ACTIVAS PARA LA ENSEÑANZA Y APRENDIZAJE CON DUA E INSERCIÓN CURRICULAR'
    resources_header: str = 'RECURSOS'
    assessment_header: str = 'ACTIVIDADES EVALUATIVAS (Técnica e instrumentos)'
    is_active: bool = True


class PlanningTemplateOut(PlanningTemplateCreate):
    id: str
    institution_id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class CurriculumItemCreate(BaseModel):
    country: str = 'Ecuador'
    level: str
    subject: str
    grade: str
    item_type: str
    code: str
    text: str
    competency_symbol: str | None = None
    insertion_symbol: str | None = None
    version: str = '2026'
    source_reference: str | None = None
    is_official: bool = True


class CurriculumItemOut(CurriculumItemCreate):
    id: str
    model_config = ConfigDict(from_attributes=True)


class CurriculumRelationCreate(BaseModel):
    source_item_id: str
    target_item_id: str
    relation_type: str = 'skill_indicator'
    is_official: bool = True


class CurriculumRelationOut(CurriculumRelationCreate):
    id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class CurriculumImportResult(BaseModel):
    batch_id: str
    imported: int
    skipped: int
    errors: list[str]


class CurriculumFacets(BaseModel):
    countries: list[str]
    levels: list[str]
    subjects: list[str]
    grades: list[str]
    item_types: list[str]
    versions: list[str]


class PlanningCreate(BaseModel):
    teacher_id: str
    skill_curriculum_id: str | None = None
    indicator_curriculum_id: str | None = None
    title: str
    subject: str
    grade: str
    area: str = ''
    academic_year: str = '2026-2027'
    trimester: str = 'PRIMER TRIMESTRE'
    unit_number: str = '1'
    unit_title: str = 'Unidad didáctica'
    weeks: int = Field(default=8, ge=1, le=52)
    learning_objective: str = ''
    methodology: str = 'ERCA'
    indicator: str
    skill: str
    competency_symbol: str | None = None
    insertion_symbol: str | None = None
    strategies: str
    resources: str
    assessment: str
    dua_representation: str = 'verde'
    dua_action_expression: str = 'verde'
    dua_engagement: str = 'verde'
    quality_score: int = Field(default=0, ge=0, le=100)


class PlanningUpdate(BaseModel):
    title: str | None = None
    subject: str | None = None
    grade: str | None = None
    area: str | None = None
    academic_year: str | None = None
    trimester: str | None = None
    unit_number: str | None = None
    unit_title: str | None = None
    weeks: int | None = Field(default=None, ge=1, le=52)
    learning_objective: str | None = None
    methodology: str | None = None
    indicator: str | None = None
    skill: str | None = None
    skill_curriculum_id: str | None = None
    indicator_curriculum_id: str | None = None
    competency_symbol: str | None = None
    insertion_symbol: str | None = None
    strategies: str | None = None
    resources: str | None = None
    assessment: str | None = None
    dua_representation: str | None = None
    dua_action_expression: str | None = None
    dua_engagement: str | None = None
    quality_score: int | None = Field(default=None, ge=0, le=100)


class PlanningOut(PlanningCreate):
    id: str
    created_by_user_id: str | None = None
    status: PlanningStatus
    quality_score: int = 0
    lifecycle_version: int = 0
    locked_at: datetime | None = None
    locked_by_user_id: str | None = None
    submitted_at: datetime | None = None
    approved_at: datetime | None = None
    published_at: datetime | None = None
    archived_at: datetime | None = None
    archived_from_status: str | None = None
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class TransitionRequest(BaseModel):
    to_status: PlanningStatus
    comment: str | None = None


class TransitionOut(BaseModel):
    id: str
    planning_id: str
    user_id: str
    from_status: PlanningStatus
    to_status: PlanningStatus
    comment: str | None = None
    action_code: str | None = None
    lifecycle_version: int = 0
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)



class PlanningVersionOut(BaseModel):
    id: str
    planning_id: str
    version_number: int
    snapshot_json: str
    change_summary: str | None = None
    created_by_user_id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class PlanningCommentCreate(BaseModel):
    body: str = Field(min_length=2, max_length=4000)


class PlanningCommentOut(BaseModel):
    id: str
    planning_id: str
    author_user_id: str
    body: str
    is_resolved: bool
    resolved_by_user_id: str | None = None
    resolved_at: datetime | None = None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class EvaluationCriterion(BaseModel):
    criterion: str = Field(min_length=2, max_length=500)
    weight: float = Field(default=1, gt=0, le=100)
    descriptor: str = ''


class EvaluationInstrumentCreate(BaseModel):
    name: str = Field(min_length=3, max_length=180)
    instrument_type: str = Field(default='rubric', max_length=50)
    instructions: str = ''
    criteria: list[EvaluationCriterion] = []
    max_score: float = Field(default=10, gt=0, le=1000)


class EvaluationInstrumentOut(BaseModel):
    id: str
    planning_id: str
    name: str
    instrument_type: str
    instructions: str
    criteria_json: str
    max_score: float
    created_by_user_id: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class PlanningQualityReport(BaseModel):
    score: int
    strengths: list[str]
    improvements: list[str]
    checks: dict[str, bool]

from app.models.entities import AcademicPeriodStatus, EnrollmentStatus, AttendanceStatus

class AcademicPeriodCreate(BaseModel):
    name: str = Field(min_length=3, max_length=120)
    start_date: datetime
    end_date: datetime
    status: AcademicPeriodStatus = AcademicPeriodStatus.draft

class AcademicPeriodOut(AcademicPeriodCreate):
    id: str
    institution_id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class CourseGroupCreate(BaseModel):
    academic_period_id: str
    grade: str
    parallel: str = 'A'
    shift: str = 'Matutina'
    level: str = 'EGB'
    tutor_teacher_id: str | None = None
    capacity: int = Field(default=40, ge=1, le=200)

class CourseGroupOut(CourseGroupCreate):
    id: str
    institution_id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class StudentCreate(BaseModel):
    identification: str = Field(min_length=3, max_length=40)
    full_name: str = Field(min_length=3, max_length=180)
    email: EmailStr | None = None
    birth_date: datetime | None = None
    guardian_name: str | None = None
    guardian_phone: str | None = None
    has_educational_support_needs: bool = False
    adaptation_grade: str | None = None
    is_active: bool = True

class StudentUpdate(BaseModel):
    full_name: str | None = None
    email: EmailStr | None = None
    guardian_name: str | None = None
    guardian_phone: str | None = None
    has_educational_support_needs: bool | None = None
    adaptation_grade: str | None = None
    is_active: bool | None = None

class StudentOut(StudentCreate):
    id: str
    institution_id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class StudentImportResult(BaseModel):
    imported: int
    skipped: int
    errors: list[str]

class EnrollmentCreate(BaseModel):
    student_id: str
    course_group_id: str
    status: EnrollmentStatus = EnrollmentStatus.active
    notes: str | None = None

class EnrollmentOut(EnrollmentCreate):
    id: str
    institution_id: str
    enrollment_date: datetime
    model_config = ConfigDict(from_attributes=True)

class AttendanceSessionCreate(BaseModel):
    course_group_id: str
    teacher_id: str | None = None
    subject: str = 'General'
    session_date: datetime
    notes: str | None = None

class AttendanceSessionOut(AttendanceSessionCreate):
    id: str
    institution_id: str
    created_by_user_id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class AttendanceRecordItem(BaseModel):
    student_id: str
    status: AttendanceStatus = AttendanceStatus.present
    observation: str | None = None

class AttendanceBulkUpsert(BaseModel):
    records: list[AttendanceRecordItem]

class AttendanceRecordOut(AttendanceRecordItem):
    id: str
    institution_id: str
    attendance_session_id: str
    recorded_at: datetime
    model_config = ConfigDict(from_attributes=True)

class GradeCategoryCreate(BaseModel):
    academic_period_id: str
    name: str
    weight: int = Field(default=100, ge=0, le=100)
    maximum_score: int = Field(default=10, ge=1, le=100)

class GradeCategoryOut(GradeCategoryCreate):
    id: str
    institution_id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class GradeEntryCreate(BaseModel):
    student_id: str
    course_group_id: str
    grade_category_id: str
    teacher_id: str | None = None
    subject: str
    activity_name: str
    score: float = Field(ge=0, le=100)
    observation: str | None = None

class GradeEntryOut(GradeEntryCreate):
    id: str
    institution_id: str
    recorded_at: datetime
    model_config = ConfigDict(from_attributes=True)

class AcademicDashboardOut(BaseModel):
    periods: int
    course_groups: int
    students: int
    active_enrollments: int
    attendance_sessions: int
    grade_entries: int
    attendance_rate: float

from app.models.entities import AcademicYearStatus, AcademicStageType

class AcademicYearCreate(BaseModel):
    code: str = Field(min_length=4, max_length=40)
    name: str = Field(min_length=4, max_length=120)
    start_date: datetime
    end_date: datetime
    country_pack: str = 'EC-PUBLIC-2026'
    status: AcademicYearStatus = AcademicYearStatus.draft
    instructional_days_target: int = Field(default=200, ge=1, le=366)

class AcademicYearOut(AcademicYearCreate):
    id: str
    institution_id: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)

class AcademicYearTransition(BaseModel):
    to_status: AcademicYearStatus
    comment: str | None = None

class AcademicStageCreate(BaseModel):
    academic_year_id: str
    parent_stage_id: str | None = None
    stage_type: AcademicStageType
    name: str = Field(min_length=2, max_length=120)
    sequence: int = Field(ge=1, le=20)
    start_date: datetime
    end_date: datetime
    weight: int = Field(default=100, ge=0, le=100)

class AcademicStageOut(AcademicStageCreate):
    id: str
    institution_id: str
    is_closed: bool
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class AcademicWeekCreate(BaseModel):
    academic_year_id: str
    stage_id: str | None = None
    number: int = Field(ge=1, le=60)
    start_date: datetime
    end_date: datetime
    instructional_days: int = Field(default=5, ge=0, le=7)
    label: str = 'Semana académica'

class AcademicWeekOut(AcademicWeekCreate):
    id: str
    institution_id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class CalendarEventCreate(BaseModel):
    academic_year_id: str
    title: str = Field(min_length=3, max_length=180)
    event_type: str = 'institutional'
    start_at: datetime
    end_at: datetime
    is_instructional: bool = False
    source: str = 'institution'
    notes: str | None = None

class CalendarEventOut(CalendarEventCreate):
    id: str
    institution_id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class AcademicCoreSummary(BaseModel):
    academic_years: int
    active_years: int
    terms: int
    partials: int
    weeks: int
    calendar_events: int
    instructional_days_planned: int

class AcademicDomainEventOut(BaseModel):
    id: str
    aggregate_type: str
    aggregate_id: str
    event_name: str
    payload: str
    actor_user_id: str
    occurred_at: datetime
    model_config = ConfigDict(from_attributes=True)


from app.models.entities import StructureStatus

class CampusCreate(BaseModel):
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=3, max_length=160)
    address: str | None = None
    city: str | None = None
    status: StructureStatus = StructureStatus.active
class CampusOut(CampusCreate):
    id: str; institution_id: str; created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class AcademicShiftCreate(BaseModel):
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=3, max_length=100)
    start_time: str = '07:00'
    end_time: str = '13:00'
    status: StructureStatus = StructureStatus.active
class AcademicShiftOut(AcademicShiftCreate):
    id: str; institution_id: str; created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class EducationLevelCreate(BaseModel):
    parent_id: str | None = None
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=3, max_length=140)
    sequence: int = Field(default=1, ge=1, le=100)
    status: StructureStatus = StructureStatus.active
class EducationLevelOut(EducationLevelCreate):
    id: str; institution_id: str; created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class GradeDefinitionCreate(BaseModel):
    education_level_id: str
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=2, max_length=140)
    sequence: int = Field(default=1, ge=1, le=100)
    minimum_age: int | None = Field(default=None, ge=0, le=30)
    maximum_age: int | None = Field(default=None, ge=0, le=40)
    status: StructureStatus = StructureStatus.active
class GradeDefinitionOut(GradeDefinitionCreate):
    id: str; institution_id: str; created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class LearningSpaceCreate(BaseModel):
    campus_id: str
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=2, max_length=140)
    space_type: str = 'classroom'
    capacity: int = Field(default=40, ge=1, le=1000)
    is_accessible: bool = True
    status: StructureStatus = StructureStatus.active
class LearningSpaceOut(LearningSpaceCreate):
    id: str; institution_id: str; created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class ClassSectionCreate(BaseModel):
    academic_year_id: str
    grade_definition_id: str
    campus_id: str
    shift_id: str
    learning_space_id: str | None = None
    parallel: str = 'A'
    modality: str = 'presencial'
    capacity: int = Field(default=40, ge=1, le=300)
    tutor_teacher_id: str | None = None
    status: StructureStatus = StructureStatus.active
class ClassSectionOut(ClassSectionCreate):
    id: str; institution_id: str; created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class AcademicStructureSummary(BaseModel):
    campuses: int
    shifts: int
    levels: int
    grades: int
    learning_spaces: int
    class_sections: int
    total_capacity: int


from app.models.entities import WorkloadType, AssignmentStatus

class InstitutionalSubjectCreate(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=2, max_length=140)
    area: str = 'General'
    weekly_hours_default: int = Field(default=4, ge=1, le=20)
    requires_special_space: bool = False
    status: StructureStatus = StructureStatus.active
class InstitutionalSubjectOut(InstitutionalSubjectCreate):
    id: str; institution_id: str; created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class WorkloadPolicyCreate(BaseModel):
    academic_year_id: str
    country_pack: str = 'EC-PUBLIC-2026'
    max_weekly_hours: int = Field(default=40, ge=1, le=80)
    max_teaching_hours: int = Field(default=30, ge=1, le=60)
    min_planning_hours: int = Field(default=2, ge=0, le=20)
    max_consecutive_teaching_hours: int = Field(default=4, ge=1, le=10)
class WorkloadPolicyOut(WorkloadPolicyCreate):
    id: str; institution_id: str; created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class TeacherAssignmentCreate(BaseModel):
    academic_year_id: str
    teacher_id: str
    class_section_id: str
    subject_id: str
    weekly_hours: int = Field(default=4, ge=1, le=20)
    is_primary: bool = True
    status: AssignmentStatus = AssignmentStatus.active
    notes: str | None = None
class TeacherAssignmentOut(TeacherAssignmentCreate):
    id: str; institution_id: str; created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class TeacherDutyCreate(BaseModel):
    academic_year_id: str
    teacher_id: str
    duty_type: WorkloadType
    name: str = Field(min_length=2, max_length=160)
    weekly_hours: int = Field(default=1, ge=1, le=40)
    status: AssignmentStatus = AssignmentStatus.active
    notes: str | None = None
class TeacherDutyOut(TeacherDutyCreate):
    id: str; institution_id: str; created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class TeacherWorkloadSummary(BaseModel):
    teachers: int
    subjects: int
    assignments: int
    duties: int
    total_teaching_hours: int
    total_non_teaching_hours: int
    overloaded_teachers: int

class TeacherWorkloadDetail(BaseModel):
    teacher_id: str
    teacher_name: str
    teaching_hours: int
    non_teaching_hours: int
    total_hours: int
    max_weekly_hours: int
    max_teaching_hours: int
    overloaded: bool

from app.models.entities import ScheduleStatus, AvailabilityType

class TimeBlockCreate(BaseModel):
    academic_year_id: str
    shift_id: str
    weekday: int = Field(ge=1, le=7)
    sequence: int = Field(ge=1, le=20)
    start_time: str = Field(pattern=r'^([01]\d|2[0-3]):[0-5]\d$')
    end_time: str = Field(pattern=r'^([01]\d|2[0-3]):[0-5]\d$')
    is_break: bool = False
    label: str = 'Bloque'
class TimeBlockOut(TimeBlockCreate):
    id: str; institution_id: str; created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class TeacherAvailabilityCreate(BaseModel):
    academic_year_id: str
    teacher_id: str
    time_block_id: str
    availability_type: AvailabilityType = AvailabilityType.available
    reason: str | None = None
class TeacherAvailabilityOut(TeacherAvailabilityCreate):
    id: str; institution_id: str; created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class ScheduleGenerateRequest(BaseModel):
    academic_year_id: str
    name: str = 'Horario institucional'

class ScheduleVersionOut(BaseModel):
    id: str; institution_id: str; academic_year_id: str; name: str; version_number: int
    status: ScheduleStatus; generated_by: str; quality_score: int; conflicts_count: int
    created_by_user_id: str; created_at: datetime; published_at: datetime | None
    model_config = ConfigDict(from_attributes=True)

class ScheduledLessonOut(BaseModel):
    id: str; institution_id: str; schedule_version_id: str; teacher_assignment_id: str
    teacher_id: str; class_section_id: str; subject_id: str; time_block_id: str
    learning_space_id: str | None; created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class ScheduleTransition(BaseModel):
    to_status: ScheduleStatus

class ScheduleSummary(BaseModel):
    time_blocks: int
    availability_rules: int
    versions: int
    published_versions: int
    scheduled_lessons: int
    unscheduled_hours: int

from app.models.entities import AttendanceSessionStatus, JustificationStatus, AlertSeverity

class SectionEnrollmentCreate(BaseModel):
    academic_year_id: str
    student_id: str
    class_section_id: str
    status: EnrollmentStatus = EnrollmentStatus.active

class SectionEnrollmentOut(SectionEnrollmentCreate):
    id: str
    institution_id: str
    enrolled_at: datetime
    model_config = ConfigDict(from_attributes=True)

class AttendanceEngineSessionCreate(BaseModel):
    scheduled_lesson_id: str
    session_date: datetime
    notes: str | None = None

class AttendanceEngineSessionOut(BaseModel):
    id: str
    institution_id: str
    academic_year_id: str
    scheduled_lesson_id: str
    class_section_id: str
    subject_id: str
    teacher_id: str
    time_block_id: str
    session_date: datetime
    status: AttendanceSessionStatus
    opened_by_user_id: str
    opened_at: datetime
    closed_at: datetime | None = None
    notes: str | None = None
    model_config = ConfigDict(from_attributes=True)

class AttendanceEngineRecordItem(BaseModel):
    student_id: str
    status: AttendanceStatus = AttendanceStatus.present
    minutes_late: int = Field(default=0, ge=0, le=1440)
    observation: str | None = None

class AttendanceEngineBulkUpsert(BaseModel):
    records: list[AttendanceEngineRecordItem]

class AttendanceEngineRecordOut(AttendanceEngineRecordItem):
    id: str
    institution_id: str
    session_id: str
    recorded_by_user_id: str
    recorded_at: datetime
    model_config = ConfigDict(from_attributes=True)

class AttendanceJustificationCreate(BaseModel):
    attendance_record_id: str
    reason: str = Field(min_length=3)
    evidence_reference: str | None = None

class AttendanceJustificationReview(BaseModel):
    status: JustificationStatus

class AttendanceJustificationOut(BaseModel):
    id: str
    institution_id: str
    attendance_record_id: str
    reason: str
    evidence_reference: str | None = None
    status: JustificationStatus
    requested_by_user_id: str
    reviewed_by_user_id: str | None = None
    reviewed_at: datetime | None = None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class AttendanceAlertOut(BaseModel):
    id: str
    institution_id: str
    academic_year_id: str
    student_id: str
    alert_type: str
    severity: AlertSeverity
    attendance_rate: int
    message: str
    is_resolved: bool
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class AttendanceStudentSummary(BaseModel):
    student_id: str
    total_sessions: int
    present: int
    absent: int
    late: int
    excused: int
    attendance_rate: int

class AttendanceEngineSummary(BaseModel):
    section_enrollments: int
    sessions: int
    records: int
    open_sessions: int
    pending_justifications: int
    active_alerts: int
    attendance_rate: int

from app.models.entities import AssessmentStatus

class GradebookCategoryCreate(BaseModel):
    academic_year_id: str
    academic_stage_id: str | None = None
    class_section_id: str
    subject_id: str
    name: str = Field(min_length=2, max_length=120)
    weight: float = Field(default=100, gt=0, le=100)
    maximum_score: float = Field(default=10, gt=0, le=1000)

class GradebookCategoryOut(GradebookCategoryCreate):
    id: str
    institution_id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class AssessmentActivityCreate(BaseModel):
    gradebook_category_id: str
    teacher_assignment_id: str
    planning_id: str | None = None
    curriculum_item_id: str | None = None
    name: str = Field(min_length=2, max_length=180)
    description: str | None = None
    activity_date: datetime
    maximum_score: float = Field(default=10, gt=0, le=1000)
    weight: float = Field(default=1, gt=0, le=100)

class AssessmentActivityOut(AssessmentActivityCreate):
    id: str
    institution_id: str
    status: AssessmentStatus
    created_by_user_id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class AssessmentActivityTransition(BaseModel):
    to_status: AssessmentStatus

class AssessmentScoreItem(BaseModel):
    student_id: str
    score: float = Field(ge=0)
    observation: str | None = None
    is_recovery: bool = False

class AssessmentScoreBulkUpsert(BaseModel):
    scores: list[AssessmentScoreItem]

class AssessmentScoreOut(AssessmentScoreItem):
    id: str
    institution_id: str
    assessment_activity_id: str
    recorded_by_user_id: str
    recorded_at: datetime
    model_config = ConfigDict(from_attributes=True)

class StudentGradebookSummary(BaseModel):
    student_id: str
    activities: int
    average_score: float
    normalized_average: float
    status: str

class GradebookSummary(BaseModel):
    categories: int
    activities: int
    scores: int
    published_activities: int
    active_alerts: int
    institutional_average: float

class PerformanceAlertOut(BaseModel):
    id: str
    institution_id: str
    academic_year_id: str
    student_id: str
    class_section_id: str
    subject_id: str
    alert_type: str
    severity: AlertSeverity
    average_score: float
    message: str
    is_resolved: bool
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

from app.models.entities import ProgressionDecision, ProgressionStatus

class ProgressionPolicyCreate(BaseModel):
    academic_year_id: str
    passing_score: float = Field(default=7, ge=0, le=10)
    recovery_score: float = Field(default=4, ge=0, le=10)
    minimum_attendance_rate: int = Field(default=80, ge=0, le=100)
    maximum_failed_subjects: int = Field(default=2, ge=0, le=20)
    country_pack: str = 'EC-BASE'

class ProgressionPolicyOut(ProgressionPolicyCreate):
    id: str
    institution_id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class ProgressionCalculateRequest(BaseModel):
    academic_year_id: str
    class_section_id: str

class ProgressionRecordOut(BaseModel):
    id: str
    institution_id: str
    academic_year_id: str
    student_id: str
    class_section_id: str
    final_average: float
    attendance_rate: int
    failed_subjects: int
    decision: ProgressionDecision
    status: ProgressionStatus
    observations: str | None = None
    calculated_by_user_id: str
    calculated_at: datetime
    approved_by_user_id: str | None = None
    approved_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)

class ProgressionTransition(BaseModel):
    to_status: ProgressionStatus
    observations: str | None = None

class ProgressionSummary(BaseModel):
    records: int
    promoted: int
    recovery: int
    supplementary: int
    retained: int
    graduated: int
    published: int
    promotion_rate: float

class SignatureConfig(BaseModel):
    role: str = Field(min_length=2, max_length=120)
    name: str = Field(default='', max_length=160)

class InstitutionalTemplateConfiguration(BaseModel):
    field_mapping: dict[str, str] = Field(default_factory=dict)
    signatures: list[SignatureConfig] = Field(default_factory=list, max_length=8)

class InstitutionalTemplateOut(BaseModel):
    id: str
    institution_id: str
    name: str
    original_filename: str
    logo_filename: str | None = None
    field_mapping_json: str
    signature_config_json: str
    is_active: bool
    created_by_user_id: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)

class InstitutionalTemplateUploadResult(InstitutionalTemplateOut):
    placeholders: list[str] = Field(default_factory=list)


class WorkflowRoundCreate(BaseModel):
    reviewer_user_id: str
    due_at: datetime | None = None

class WorkflowRoundOut(BaseModel):
    id: str
    planning_id: str
    round_number: int
    reviewer_user_id: str
    assigned_by_user_id: str
    status: str
    due_at: datetime | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class WorkflowObservationCreate(BaseModel):
    category: str = 'pedagogical'
    priority: str = 'medium'
    description: str = Field(min_length=5)
    suggested_correction: str | None = None

class WorkflowObservationUpdate(BaseModel):
    status: str

class WorkflowObservationOut(BaseModel):
    id: str
    review_round_id: str
    planning_version_id: str | None
    author_user_id: str
    category: str
    priority: str
    description: str
    suggested_correction: str | None
    status: str
    resolved_by_user_id: str | None
    resolved_at: datetime | None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class WorkflowApprovalCreate(BaseModel):
    stage_order: int = Field(ge=1, le=20)
    stage_name: str = Field(min_length=3, max_length=100)
    approver_user_id: str

class WorkflowApprovalDecision(BaseModel):
    decision: str
    comment: str | None = None

class WorkflowApprovalOut(BaseModel):
    id: str
    planning_id: str
    stage_order: int
    stage_name: str
    approver_user_id: str
    status: str
    comment: str | None
    decided_at: datetime | None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class WorkflowSummary(BaseModel):
    rounds: int
    open_observations: int
    overdue_rounds: int
    pending_approvals: int
    approved_stages: int
    ready_for_publication: bool


# --- EAIOS Foundation v1.8 schemas -----------------------------------------
class AgentCreate(BaseModel):
    agent_code: str = Field(min_length=2, max_length=80)
    name: str = Field(min_length=2, max_length=160)
    version: str = '1.0.0'
    domain: str = 'planning'
    description: str = ''
    capabilities: list[str] = []
    permissions: list[str] = []
    provider_key: str = 'mock-deterministic'

class AgentOut(BaseModel):
    id: str
    institution_id: str
    agent_code: str
    name: str
    version: str
    domain: str
    description: str
    capabilities_json: str
    permissions_json: str
    provider_key: str
    status: str
    is_system: bool
    created_by_user_id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class ToolCreate(BaseModel):
    tool_code: str = Field(min_length=2, max_length=80)
    name: str = Field(min_length=2, max_length=160)
    version: str = '1.0.0'
    description: str = ''
    required_permission: str | None = None
    configuration: dict = {}

class ToolOut(BaseModel):
    id: str
    institution_id: str
    tool_code: str
    name: str
    version: str
    description: str
    required_permission: str | None
    configuration_json: str
    is_active: bool
    created_by_user_id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class AISessionCreate(BaseModel):
    purpose: str = Field(default='general', min_length=2, max_length=160)
    context: dict = {}

class AISessionOut(BaseModel):
    id: str
    institution_id: str
    user_id: str
    purpose: str
    context_json: str
    status: str
    created_at: datetime
    completed_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)

class AgentExecutionRequest(BaseModel):
    session_id: str
    agent_code: str = 'EA-002'
    input: dict

class AgentExecutionOut(BaseModel):
    id: str
    institution_id: str
    session_id: str
    agent_definition_id: str
    requested_by_user_id: str
    input_json: str
    output_json: str | None = None
    status: str
    provider_key: str
    duration_ms: int | None = None
    tokens_input: int
    tokens_output: int
    error_message: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)

class EAIOSSummary(BaseModel):
    agents: int
    active_agents: int
    tools: int
    sessions: int
    executions: int
    successful_executions: int
    failed_executions: int


# --- Enterprise Cognitive Runtime v2.0 schemas -----------------------------
class CognitiveRuntimeRequest(BaseModel):
    session_id: str
    agent_code: str = 'EA-002'
    input: dict
    minimum_quality: int = Field(default=70, ge=0, le=100)

class CognitiveRuntimeOut(BaseModel):
    execution_id: str
    status: str
    provider_key: str
    quality_score: int
    duration_ms: int
    output: dict
    trace: dict

class CognitiveRuntimeCapabilities(BaseModel):
    runtime_version: str
    providers: list[str]
    skills: list[str]
    agents: list[str]

# --- EduCore Kernel Sprint 1 v1.9 schemas ---------------------------------
class OrganizationCreate(BaseModel):
    legal_name: str = Field(min_length=3, max_length=180)
    commercial_name: str = Field(min_length=3, max_length=180)
    tax_identifier: str | None = Field(default=None, max_length=80)
    country: str = 'Ecuador'
    timezone: str = 'America/Guayaquil'

class OrganizationOut(OrganizationCreate):
    id: str
    status: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)

class ConfigurationUpsert(BaseModel):
    scope: str = Field(default='institution', pattern='^(global|organization|institution|user|ai|workflow)$')
    scope_id: str = 'default'
    key: str = Field(min_length=2, max_length=160)
    value: object
    is_secret: bool = False

class ConfigurationOut(BaseModel):
    id: str
    institution_id: str
    scope: str
    scope_id: str
    key: str
    value: object | None = None
    is_secret: bool
    version: int
    updated_at: datetime

class AuditEntryOut(BaseModel):
    id: str
    institution_id: str
    user_id: str | None
    module: str
    entity_type: str
    entity_id: str | None
    action: str
    before_json: str | None
    after_json: str | None
    correlation_id: str | None
    ip_address: str | None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class KernelSummary(BaseModel):
    organizations: int
    configuration_entries: int
    audit_entries: int
    active_sessions: int

class RefreshRequest(BaseModel):
    refresh_token: str

class AuthTokenOut(BaseModel):
    access_token: str
    refresh_token: str
    session_id: str
    token_type: str = 'bearer'

class LogoutRequest(BaseModel):
    session_id: str

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=8)

class SessionOut(BaseModel):
    id: str
    device: str | None
    ip_address: str | None
    status: str
    created_at: datetime
    expires_at: datetime
    model_config = ConfigDict(from_attributes=True)


class UserInvitationCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=3,max_length=160)
    role: UserRole = UserRole.teacher
    expires_hours: int = Field(default=72,ge=1,le=720)

class UserInvitationOut(BaseModel):
    id: str
    institution_id: str
    email: EmailStr
    full_name: str
    role: UserRole
    expires_at: datetime
    accepted_at: datetime | None
    revoked_at: datetime | None
    created_at: datetime
    development_token: str | None = None
    model_config = ConfigDict(from_attributes=True)

class AcceptInvitationRequest(BaseModel):
    token: str
    password: str = Field(min_length=8)

class UserCampusAssignmentCreate(BaseModel):
    campus_id: str
    is_primary: bool = False

class UserCampusAssignmentOut(BaseModel):
    id: str
    institution_id: str
    user_id: str
    campus_id: str
    is_primary: bool
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class BulkUserImportResult(BaseModel):
    created: int
    skipped: int
    errors: list[str]

class UserAccessSummary(BaseModel):
    users: int
    active_users: int
    blocked_users: int
    pending_invitations: int
    active_sessions: int


class PlanningWorkspaceCreate(BaseModel):
    planning_id: str
    active_section: str = 'general'
    layout: dict = Field(default_factory=dict)

class PlanningWorkspaceUpdate(BaseModel):
    active_section: str | None = None
    layout: dict | None = None

class PlanningWorkspaceOut(BaseModel):
    id: str
    institution_id: str
    planning_id: str
    owner_user_id: str
    active_section: str
    layout_json: str
    autosave_sequence: int
    last_autosaved_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)

class PlanningAutosaveRequest(BaseModel):
    changes: PlanningUpdate
    active_section: str | None = None
    expected_sequence: int | None = None

class PlanningRecommendationCreate(BaseModel):
    section: str
    title: str
    suggestion: str
    proposed_value: str | None = None
    agent_code: str = 'EA-002'

class PlanningRecommendationAction(BaseModel):
    action: str

class PlanningRecommendationOut(BaseModel):
    id: str
    institution_id: str
    planning_id: str
    section: str
    agent_code: str
    title: str
    suggestion: str
    proposed_value: str | None = None
    status: PlanningRecommendationStatus
    created_by_user_id: str
    resolved_by_user_id: str | None = None
    created_at: datetime
    resolved_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)

class PlanningTimelineOut(BaseModel):
    id: str
    institution_id: str
    planning_id: str
    user_id: str
    event_type: str
    section: str | None = None
    description: str
    metadata_json: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class PlanningStudioSummary(BaseModel):
    planning: PlanningOut
    workspace: PlanningWorkspaceOut
    quality: PlanningQualityReport
    recommendations: list[PlanningRecommendationOut]
    versions: list[PlanningVersionOut]
    timeline: list[PlanningTimelineOut]

class PlanningLifecycleRequest(BaseModel):
    comment: str | None = None
    minimum_quality: int = Field(default=70, ge=0, le=100)

class PlanningLifecycleActionOut(BaseModel):
    code: str
    label: str
    target_status: PlanningStatus
    requires_comment: bool

class PlanningLifecycleStateOut(BaseModel):
    planning_id: str
    status: PlanningStatus
    lifecycle_version: int
    is_locked: bool
    locked_at: datetime | None = None
    locked_by_user_id: str | None = None
    available_actions: list[PlanningLifecycleActionOut]

class PlanningEngineReport(BaseModel):
    is_valid: bool
    score: int
    dimensions: dict[str, int]
    errors: list[dict]
    warnings: list[dict]
    rules: list[dict]

class PlanningValidationRunOut(BaseModel):
    id: str
    planning_id: str
    requested_by_user_id: str
    is_valid: bool
    score: int
    errors_json: str
    warnings_json: str
    dimensions_json: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class PlanningDomainEventOut(BaseModel):
    id: str
    planning_id: str
    actor_user_id: str
    event_name: str
    aggregate_version: int
    payload_json: str
    occurred_at: datetime
    model_config = ConfigDict(from_attributes=True)

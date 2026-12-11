"""SQLAlchemy ORM models for the 20 core JPAIS Governance tables."""
from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from database.connection import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    role_code = Column(String(64), unique=True, nullable=False, index=True)
    role_name = Column(String(128), nullable=False)
    description = Column(Text, nullable=True)
    permissions = Column(Text, nullable=False, default="[]")  # JSON list of permission strings
    status = Column(String(32), nullable=False, default="ACTIVE")

    users = relationship("User", back_populates="role")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(150), nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False, index=True)
    division_id = Column(Integer, ForeignKey("divisions.id"), nullable=True, index=True)
    active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)
    last_login = Column(DateTime(timezone=True), nullable=True)

    role = relationship("Role", back_populates="users")
    division = relationship("Division")


class Division(Base):
    __tablename__ = "divisions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    division_code = Column(String(32), unique=True, nullable=False, index=True)
    division_name = Column(String(180), nullable=False)
    mandate = Column(Text, nullable=True)
    responsibilities = Column(Text, nullable=True)
    status = Column(String(32), nullable=False, default="PROPOSED")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    processes = relationship("Process", back_populates="owner_division")
    raci_assignments = relationship("RaciAssignment", back_populates="division")


class Process(Base):
    __tablename__ = "processes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    process_code = Column(String(64), unique=True, nullable=False, index=True)
    process_name = Column(String(200), nullable=False)
    process_domain = Column(String(128), nullable=False, index=True)
    description = Column(Text, nullable=True)
    process_owner_id = Column(Integer, ForeignKey("divisions.id"), nullable=False, index=True)
    trigger = Column(Text, nullable=True)
    inputs = Column(Text, nullable=True)
    outputs = Column(Text, nullable=True)
    status = Column(String(32), nullable=False, default="PROPOSED")
    version = Column(String(32), nullable=False, default="1.0")

    owner_division = relationship("Division", back_populates="processes")
    raci_assignments = relationship("RaciAssignment", back_populates="process", cascade="all, delete-orphan")


class RaciAssignment(Base):
    __tablename__ = "raci_assignments"
    __table_args__ = (
        UniqueConstraint("process_id", "division_id", name="uq_raci_process_division"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    process_id = Column(Integer, ForeignKey("processes.id", ondelete="CASCADE"), nullable=False, index=True)
    division_id = Column(Integer, ForeignKey("divisions.id"), nullable=False, index=True)
    responsibility_type = Column(String(4), nullable=False)  # R, A, C, I
    justification = Column(Text, nullable=True)
    approval_status = Column(String(32), nullable=False, default="PROPOSED")

    process = relationship("Process", back_populates="raci_assignments")
    division = relationship("Division", back_populates="raci_assignments")


class AuthorityRecord(Base):
    __tablename__ = "authority_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    authority_code = Column(String(64), unique=True, nullable=False, index=True)
    authority_category = Column(String(128), nullable=False, index=True)
    decision_description = Column(Text, nullable=False)
    initiating_division_id = Column(Integer, ForeignKey("divisions.id"), nullable=True)
    reviewing_division_id = Column(Integer, ForeignKey("divisions.id"), nullable=True)
    approving_role_id = Column(Integer, ForeignKey("roles.id"), nullable=False, index=True)
    execution_division_id = Column(Integer, ForeignKey("divisions.id"), nullable=True)
    oversight_division_id = Column(Integer, ForeignKey("divisions.id"), nullable=True)
    authority_level = Column(String(64), nullable=False)
    financial_threshold = Column(Float, nullable=True)  # Null unless explicitly approved
    conditions = Column(Text, nullable=True)
    status = Column(String(32), nullable=False, default="PROPOSED")
    effective_date = Column(Date, nullable=True)
    expiry_date = Column(Date, nullable=True)

    approving_role = relationship("Role")


class Programme(Base):
    __tablename__ = "programmes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    programme_code = Column(String(64), unique=True, nullable=False, index=True)
    programme_name = Column(String(200), nullable=False)
    strategic_objective = Column(Text, nullable=True)
    programme_description = Column(Text, nullable=True)
    owner_division_id = Column(Integer, ForeignKey("divisions.id"), nullable=False, index=True)
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)
    status = Column(String(32), nullable=False, default="PROPOSED")
    expected_outcomes = Column(Text, nullable=True)

    owner_division = relationship("Division")
    activities = relationship("Activity", back_populates="programme", cascade="all, delete-orphan")


class Activity(Base):
    __tablename__ = "activities"

    id = Column(Integer, primary_key=True, autoincrement=True)
    activity_code = Column(String(64), unique=True, nullable=False, index=True)
    programme_id = Column(Integer, ForeignKey("programmes.id", ondelete="CASCADE"), nullable=False, index=True)
    activity_name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    owner_division_id = Column(Integer, ForeignKey("divisions.id"), nullable=False, index=True)
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)
    expected_outputs = Column(Text, nullable=True)
    performance_indicators = Column(Text, nullable=True)
    status = Column(String(32), nullable=False, default="PLANNED")

    programme = relationship("Programme", back_populates="activities")
    owner_division = relationship("Division")


class BudgetRequest(Base):
    __tablename__ = "budget_requests"

    id = Column(Integer, primary_key=True, autoincrement=True)
    request_code = Column(String(64), unique=True, nullable=False, index=True)
    programme_id = Column(Integer, ForeignKey("programmes.id"), nullable=False, index=True)
    activity_id = Column(Integer, ForeignKey("activities.id"), nullable=True, index=True)
    requesting_division_id = Column(Integer, ForeignKey("divisions.id"), nullable=False, index=True)
    request_title = Column(String(220), nullable=False)
    strategic_justification = Column(Text, nullable=True)
    necessity_justification = Column(Text, nullable=True)
    requested_amount = Column(Float, nullable=False, default=0.0)
    funding_source = Column(String(128), nullable=True)
    funding_verification_status = Column(String(32), nullable=False, default="UNCONFIRMED")
    implementation_start = Column(Date, nullable=True)
    implementation_end = Column(Date, nullable=True)
    submission_date = Column(Date, nullable=True)
    completeness_status = Column(String(32), nullable=False, default="INCOMPLETE")
    financial_status = Column(String(32), nullable=False, default="DRAFT")
    risk_status = Column(String(32), nullable=False, default="UNASSESSED")
    recommendation = Column(String(64), nullable=True)
    approval_status = Column(String(48), nullable=False, default="PENDING")
    clearance_status = Column(String(48), nullable=False, default="NOT_CLEARED")
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)

    programme = relationship("Programme")
    activity = relationship("Activity")
    requesting_division = relationship("Division")
    creator = relationship("User")
    items = relationship("BudgetItem", back_populates="budget_request", cascade="all, delete-orphan")
    reviews = relationship("FinancialReview", back_populates="budget_request", cascade="all, delete-orphan")
    approvals = relationship("ApprovalRecord", back_populates="budget_request", cascade="all, delete-orphan")
    expenditures = relationship("Expenditure", back_populates="budget_request", cascade="all, delete-orphan")


class BudgetItem(Base):
    __tablename__ = "budget_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    budget_request_id = Column(Integer, ForeignKey("budget_requests.id", ondelete="CASCADE"), nullable=False, index=True)
    item_description = Column(String(255), nullable=False)
    specification = Column(Text, nullable=True)
    quantity = Column(Float, nullable=False, default=0.0)
    unit = Column(String(48), nullable=False, default="unit")
    unit_cost = Column(Float, nullable=False, default=0.0)
    total_cost = Column(Float, nullable=False, default=0.0)
    justification = Column(Text, nullable=True)
    price_evidence_reference = Column(String(255), nullable=True)

    budget_request = relationship("BudgetRequest", back_populates="items")


class FinancialReview(Base):
    __tablename__ = "financial_reviews"

    id = Column(Integer, primary_key=True, autoincrement=True)
    budget_request_id = Column(Integer, ForeignKey("budget_requests.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewer_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    review_type = Column(String(32), nullable=False)
    assessment = Column(Text, nullable=True)
    findings = Column(Text, nullable=True)
    recommendation = Column(String(64), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    budget_request = relationship("BudgetRequest", back_populates="reviews")
    reviewer = relationship("User")


class ApprovalRecord(Base):
    __tablename__ = "approval_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    budget_request_id = Column(Integer, ForeignKey("budget_requests.id", ondelete="CASCADE"), nullable=False, index=True)
    decision = Column(String(48), nullable=False)
    approved_amount = Column(Float, nullable=False, default=0.0)
    decision_rationale = Column(Text, nullable=False)
    decision_maker_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    authority_reference = Column(String(128), nullable=False)
    decision_date = Column(Date, nullable=False)
    conditions = Column(Text, nullable=True)
    conditions_met = Column(Boolean, nullable=False, default=True)
    record_status = Column(String(32), nullable=False, default="ACTIVE")
    compensating_control_note = Column(Text, nullable=True)

    budget_request = relationship("BudgetRequest", back_populates="approvals")
    decision_maker = relationship("User")


class Expenditure(Base):
    __tablename__ = "expenditures"

    id = Column(Integer, primary_key=True, autoincrement=True)
    budget_request_id = Column(Integer, ForeignKey("budget_requests.id", ondelete="CASCADE"), nullable=False, index=True)
    expenditure_reference = Column(String(64), unique=True, nullable=False, index=True)
    expenditure_description = Column(Text, nullable=False)
    expenditure_date = Column(Date, nullable=False)
    amount = Column(Float, nullable=False, default=0.0)
    supporting_evidence_reference = Column(String(255), nullable=True)
    verification_status = Column(String(32), nullable=False, default="PENDING_VERIFICATION")
    entered_by = Column(Integer, ForeignKey("users.id"), nullable=False)

    budget_request = relationship("BudgetRequest", back_populates="expenditures")
    enterer = relationship("User")


class BudgetAmendment(Base):
    __tablename__ = "budget_amendments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    budget_request_id = Column(Integer, ForeignKey("budget_requests.id", ondelete="CASCADE"), nullable=False, index=True)
    original_amount = Column(Float, nullable=False)
    revised_amount = Column(Float, nullable=False)
    variance_amount = Column(Float, nullable=False)
    justification = Column(Text, nullable=False)
    approval_status = Column(String(32), nullable=False, default="PENDING")
    approval_reference = Column(String(128), nullable=True)
    submitted_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class Risk(Base):
    __tablename__ = "risks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    risk_code = Column(String(64), unique=True, nullable=False, index=True)
    related_process_id = Column(Integer, ForeignKey("processes.id"), nullable=True, index=True)
    related_budget_request_id = Column(Integer, ForeignKey("budget_requests.id"), nullable=True, index=True)
    risk_description = Column(Text, nullable=False)
    likelihood = Column(String(32), nullable=False)
    impact = Column(String(32), nullable=False)
    risk_level = Column(String(32), nullable=False, index=True)
    mitigation = Column(Text, nullable=True)
    owner_division_id = Column(Integer, ForeignKey("divisions.id"), nullable=False, index=True)
    status = Column(String(32), nullable=False, default="OPEN")

    owner_division = relationship("Division")
    controls = relationship("Control", back_populates="risk", cascade="all, delete-orphan")


class Control(Base):
    __tablename__ = "controls"

    id = Column(Integer, primary_key=True, autoincrement=True)
    control_code = Column(String(64), unique=True, nullable=False, index=True)
    related_risk_id = Column(Integer, ForeignKey("risks.id", ondelete="CASCADE"), nullable=False, index=True)
    control_objective = Column(Text, nullable=False)
    control_description = Column(Text, nullable=False)
    control_owner_division_id = Column(Integer, ForeignKey("divisions.id"), nullable=False)
    frequency = Column(String(64), nullable=False)
    evidence_reference = Column(String(255), nullable=True)
    status = Column(String(32), nullable=False, default="ACTIVE")

    risk = relationship("Risk", back_populates="controls")
    owner_division = relationship("Division")


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_entity", "entity_type", "entity_id"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    action = Column(String(64), nullable=False, index=True)
    entity_type = Column(String(64), nullable=False)
    entity_id = Column(String(64), nullable=True)
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    timestamp = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    result = Column(String(32), nullable=False, default="SUCCESS")

    user = relationship("User")


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    document_code = Column(String(64), unique=True, nullable=False, index=True)
    document_title = Column(String(220), nullable=False)
    document_type = Column(String(64), nullable=False)
    related_entity_type = Column(String(64), nullable=True)
    related_entity_id = Column(String(64), nullable=True)
    file_reference = Column(String(255), nullable=False)
    version = Column(String(32), nullable=False, default="1.0")
    classification = Column(String(32), nullable=False, default="INTERNAL")
    status = Column(String(32), nullable=False, default="ACTIVE")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    notification_type = Column(String(64), nullable=False)
    message = Column(Text, nullable=False)
    related_entity_type = Column(String(64), nullable=True)
    related_entity_id = Column(String(64), nullable=True)
    read_status = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class SystemSetting(Base):
    __tablename__ = "system_settings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    setting_key = Column(String(128), unique=True, nullable=False, index=True)
    setting_value = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

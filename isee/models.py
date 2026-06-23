from __future__ import annotations

from sqlalchemy import Boolean, Float, ForeignKey, Integer, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base
from .utils import now_iso


class TimestampMixin:
    created_at: Mapped[str] = mapped_column(Text, default=now_iso, nullable=False)


class Portal(Base, TimestampMixin):
    __tablename__ = "portals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    portal_key: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    region: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    status: Mapped[str] = mapped_column(Text, default="pending")
    last_registered_at: Mapped[str | None] = mapped_column(Text)
    last_checked_at: Mapped[str | None] = mapped_column(Text)
    last_check_status: Mapped[str | None] = mapped_column(Text)
    consecutive_failures: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[str] = mapped_column(Text, default=now_iso, nullable=False)

    registrations: Mapped[list["RegistrationSnapshot"]] = relationship(back_populates="portal")
    blocks: Mapped[list["Block"]] = relationship(back_populates="portal")


class RegistrationSnapshot(Base, TimestampMixin):
    __tablename__ = "registration_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    portal_id: Mapped[int] = mapped_column(ForeignKey("portals.id"), nullable=False)
    captured_at: Mapped[str] = mapped_column(Text, nullable=False)
    screenshot_path: Mapped[str | None] = mapped_column(Text)
    html_path: Mapped[str | None] = mapped_column(Text)
    raw_blocks_path: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text)

    portal: Mapped[Portal] = relationship(back_populates="registrations")


class Block(Base, TimestampMixin):
    __tablename__ = "blocks"
    __table_args__ = (UniqueConstraint("portal_id", "block_key"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    portal_id: Mapped[int] = mapped_column(ForeignKey("portals.id"), nullable=False)
    block_key: Mapped[str] = mapped_column(Text, nullable=False)
    admin_label: Mapped[str | None] = mapped_column(Text)
    auto_label: Mapped[str | None] = mapped_column(Text)
    priority: Mapped[str] = mapped_column(Text, default="Ignore", nullable=False)
    monitor_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    bbox_x: Mapped[float] = mapped_column(Float, nullable=False)
    bbox_y: Mapped[float] = mapped_column(Float, nullable=False)
    bbox_width: Mapped[float] = mapped_column(Float, nullable=False)
    bbox_height: Mapped[float] = mapped_column(Float, nullable=False)
    dom_candidates_json: Mapped[str | None] = mapped_column(Text)
    monitorability_score: Mapped[float | None] = mapped_column(Float)
    confidence: Mapped[float | None] = mapped_column(Float)
    updated_at: Mapped[str] = mapped_column(Text, default=now_iso, nullable=False)

    portal: Mapped[Portal] = relationship(back_populates="blocks")


class Profile(Base, TimestampMixin):
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    portal_id: Mapped[int] = mapped_column(ForeignKey("portals.id"), nullable=False)
    profile_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    profile_json_path: Mapped[str] = mapped_column(Text, nullable=False)
    activated_at: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Run(Base, TimestampMixin):
    __tablename__ = "runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_type: Mapped[str] = mapped_column(Text, nullable=False)
    started_at: Mapped[str] = mapped_column(Text, nullable=False)
    finished_at: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    total_portals: Mapped[int] = mapped_column(Integer, default=0)
    success_count: Mapped[int] = mapped_column(Integer, default=0)
    failed_count: Mapped[int] = mapped_column(Integer, default=0)
    new_count: Mapped[int] = mapped_column(Integer, default=0)
    disappeared_count: Mapped[int] = mapped_column(Integer, default=0)
    title_changed_count: Mapped[int] = mapped_column(Integer, default=0)
    duration_seconds: Mapped[float | None] = mapped_column(Float)


class PageSnapshot(Base, TimestampMixin):
    __tablename__ = "page_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("runs.id"), nullable=False)
    portal_id: Mapped[int] = mapped_column(ForeignKey("portals.id"), nullable=False)
    captured_at: Mapped[str] = mapped_column(Text, nullable=False)
    screenshot_path: Mapped[str | None] = mapped_column(Text)
    html_path: Mapped[str | None] = mapped_column(Text)
    items_json_path: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text)


class Item(Base, TimestampMixin):
    __tablename__ = "items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    item_key: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    portal_id: Mapped[int] = mapped_column(ForeignKey("portals.id"), nullable=False)
    block_id: Mapped[int] = mapped_column(ForeignKey("blocks.id"), nullable=False)
    priority: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    url: Mapped[str | None] = mapped_column(Text)
    first_seen_at: Mapped[str] = mapped_column(Text, nullable=False)
    last_seen_at: Mapped[str] = mapped_column(Text, nullable=False)
    current_status: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[str] = mapped_column(Text, default=now_iso, nullable=False)


class SnapshotItem(Base, TimestampMixin):
    __tablename__ = "snapshot_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    snapshot_id: Mapped[int] = mapped_column(ForeignKey("page_snapshots.id"), nullable=False)
    item_id: Mapped[int | None] = mapped_column(ForeignKey("items.id"))
    portal_id: Mapped[int] = mapped_column(ForeignKey("portals.id"), nullable=False)
    block_id: Mapped[int] = mapped_column(ForeignKey("blocks.id"), nullable=False)
    priority: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    url: Mapped[str | None] = mapped_column(Text)
    position: Mapped[int | None] = mapped_column(Integer)
    raw_text: Mapped[str | None] = mapped_column(Text)
    item_key: Mapped[str] = mapped_column(Text, nullable=False)


class ItemEvent(Base, TimestampMixin):
    __tablename__ = "item_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("runs.id"), nullable=False)
    snapshot_id: Mapped[int] = mapped_column(ForeignKey("page_snapshots.id"), nullable=False)
    item_id: Mapped[int | None] = mapped_column(ForeignKey("items.id"))
    portal_id: Mapped[int] = mapped_column(ForeignKey("portals.id"), nullable=False)
    block_id: Mapped[int] = mapped_column(ForeignKey("blocks.id"), nullable=False)
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    old_title: Mapped[str | None] = mapped_column(Text)
    new_title: Mapped[str | None] = mapped_column(Text)
    old_url: Mapped[str | None] = mapped_column(Text)
    new_url: Mapped[str | None] = mapped_column(Text)
    notified_at: Mapped[str | None] = mapped_column(Text)
    notification_status: Mapped[str | None] = mapped_column(Text)


class Failure(Base, TimestampMixin):
    __tablename__ = "failures"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int | None] = mapped_column(ForeignKey("runs.id"))
    portal_id: Mapped[int] = mapped_column(ForeignKey("portals.id"), nullable=False)
    failed_at: Mapped[str] = mapped_column(Text, nullable=False)
    stage: Mapped[str] = mapped_column(Text, nullable=False)
    error_type: Mapped[str | None] = mapped_column(Text)
    error_message: Mapped[str | None] = mapped_column(Text)
    screenshot_path: Mapped[str | None] = mapped_column(Text)
    html_path: Mapped[str | None] = mapped_column(Text)
    log_path: Mapped[str | None] = mapped_column(Text)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)

"""OOP Django-like ModelAdmin, TabularInline, AdminAction, and audit log abstractions."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Deque, Dict, List, Optional, Sequence, Tuple, Type

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.database import Base
from app.core.security import SecurityService


@dataclass(frozen=True)
class FieldSpec:
    """Declarative metadata describing how a model field renders and validates in Admin."""

    name: str
    label: str
    input_type: str = "text"  # text | textarea | password | checkbox | select | number | decimal
    required: bool = False
    help_text: str = ""
    related_model: Optional[Type[Base]] = None
    sensitive: bool = False
    readonly: bool = False


@dataclass(frozen=True)
class FilterSpec:
    """Declarative specification for a right-hand Django Admin list filter."""

    field_name: str
    title: str
    is_boolean: bool = False
    related_model: Optional[Type[Base]] = None
    related_label_attr: str = "name"


@dataclass(frozen=True)
class TabularInline:
    """Django `admin.TabularInline` equivalent for editing FK child rows on a parent page."""

    model: Type[Base]
    target_slug: Optional[str]
    fk_field: str
    verbose_name: str
    verbose_name_plural: str
    fields: Sequence[FieldSpec]
    row_pk_attr: str = "id"


@dataclass(frozen=True)
class AdminAction:
    """Bulk action executable against selected changelist rows inside an atomic transaction."""

    name: str
    label: str
    requires_confirmation: bool = False
    handler: Optional[Callable[[Session, List[Any]], Tuple[int, str]]] = None


@dataclass(frozen=True)
class AdminActionLogEntry:
    """Recent action entry displayed on the Django Admin dashboard sidebar."""

    action_type: str  # add | change | delete
    model_slug: str
    model_label: str
    object_id: Optional[int]
    object_repr: str
    username: str
    timestamp: datetime


class RecentActionsStore:
    """In-memory bounded audit log recording recent admin CRUD operations."""

    def __init__(self, max_entries: int = 30) -> None:
        """Initialize the bounded deque store."""
        self._entries: Deque[AdminActionLogEntry] = deque(maxlen=max_entries)

    def record(
        self,
        *,
        action_type: str,
        model_slug: str,
        model_label: str,
        object_id: Optional[int],
        object_repr: str,
        username: str,
    ) -> None:
        """Append a new admin action record to the front of the log."""
        self._entries.appendleft(
            AdminActionLogEntry(
                action_type=action_type,
                model_slug=model_slug,
                model_label=model_label,
                object_id=object_id,
                object_repr=object_repr,
                username=username,
                timestamp=datetime.now(timezone.utc),
            )
        )

    def list_recent(self, limit: int = 12) -> List[AdminActionLogEntry]:
        """Return the most recent admin action entries."""
        return list(self._entries)[:limit]


class ModelAdmin:
    """Declarative OOP base class modeled directly after `django.contrib.admin.ModelAdmin`.

    Supports changelist display, sortable columns, multi-field search, right-sidebar
    filtering, SQL pagination, eager loading (zero N+1), bulk actions, and tabular inlines.
    """

    model: Type[Base]
    slug: str = ""
    app_label: str = "HeyDoctor Core"
    verbose_name: str = ""
    verbose_name_plural: str = ""
    pk_attr: str = "id"

    list_display: Sequence[Tuple[str, str]] = ()  # (attr_or_method, column_header)
    list_display_links: Sequence[str] = ()
    sortable_fields: Dict[str, Any] = {}
    search_fields: Sequence[Any] = ()
    list_filter: Sequence[FilterSpec] = ()
    default_ordering: str = "-id"
    list_per_page: int = 25

    form_fields: Sequence[FieldSpec] = ()
    inlines: Sequence[TabularInline] = ()
    eager_load_attrs: Sequence[Any] = ()
    custom_actions: Sequence[AdminAction] = ()

    def get_actions(self) -> List[AdminAction]:
        """Return all available bulk actions including Django's default delete action."""
        delete_action = AdminAction(
            name="delete_selected",
            label=f"선택한 {self.verbose_name_plural} 삭제",
            requires_confirmation=True,
        )
        return [delete_action, *self.custom_actions]

    def get_action(self, action_name: str) -> Optional[AdminAction]:
        """Look up a registered bulk action by name."""
        for action in self.get_actions():
            if action.name == action_name:
                return action
        return None

    def get_load_options(self) -> Sequence[Any]:
        """Return SQLAlchemy loader options (override for custom `selectinload`/`joinedload`)."""
        return tuple(joinedload(rel_attr) for rel_attr in self.eager_load_attrs)

    def get_base_select(self) -> Any:
        """Build base SQLAlchemy `select()` statement with configured eager load options."""
        stmt = select(self.model)
        load_options = self.get_load_options()
        if load_options:
            stmt = stmt.options(*load_options)
        return stmt

    def _apply_search_and_filters(
        self,
        stmt: Any,
        *,
        search_query: str = "",
        filters: Optional[Dict[str, str]] = None,
    ) -> Any:
        """Apply parameterized search and filter predicates to a SQLAlchemy statement."""
        joined_models: set[Type[Base]] = set()

        if search_query and self.search_fields:
            clean_query = search_query.strip()
            if clean_query:
                conditions = []
                for field_expr in self.search_fields:
                    parent_class = getattr(field_expr, "class_", None)
                    if parent_class is not None and parent_class is not self.model and parent_class not in joined_models:
                        stmt = stmt.outerjoin(parent_class)
                        joined_models.add(parent_class)
                    conditions.append(field_expr.ilike(f"%{clean_query}%"))
                stmt = stmt.where(or_(*conditions))

        if filters:
            filter_map = {spec.field_name: spec for spec in self.list_filter}
            for key, raw_value in filters.items():
                if key not in filter_map or raw_value == "":
                    continue
                spec = filter_map[key]
                column = getattr(self.model, spec.field_name)
                if spec.is_boolean:
                    if raw_value in ("1", "true", "True"):
                        stmt = stmt.where(column.is_(True))
                    elif raw_value in ("0", "false", "False"):
                        stmt = stmt.where(column.is_(False))
                elif spec.related_model is not None:
                    try:
                        stmt = stmt.where(column == int(raw_value))
                    except ValueError:
                        continue
                else:
                    stmt = stmt.where(column == raw_value)

        return stmt

    def query_changelist(
        self,
        session: Session,
        *,
        search_query: str = "",
        filters: Optional[Dict[str, str]] = None,
        ordering: Optional[str] = None,
        page: int = 1,
        show_all: bool = False,
    ) -> Tuple[List[Any], int, int]:
        """Execute paginated changelist query with eager loading (zero N+1).

        Returns:
            Tuple `(rows, filtered_total_count, overall_total_count)`.
        """
        overall_total = int(session.scalar(select(func.count()).select_from(self.model)) or 0)

        count_stmt = select(func.count()).select_from(self.model)
        count_stmt = self._apply_search_and_filters(
            count_stmt,
            search_query=search_query,
            filters=filters,
        )
        filtered_total = int(session.scalar(count_stmt) or 0)

        data_stmt = self.get_base_select()
        data_stmt = self._apply_search_and_filters(
            data_stmt,
            search_query=search_query,
            filters=filters,
        )

        order_key = ordering or self.default_ordering
        is_desc = order_key.startswith("-")
        col_name = order_key.lstrip("-")
        order_col = self.sortable_fields.get(col_name) or getattr(self.model, self.pk_attr)
        data_stmt = data_stmt.order_by(desc(order_col) if is_desc else asc(order_col))

        if not show_all:
            safe_page = max(1, page)
            offset = (safe_page - 1) * self.list_per_page
            data_stmt = data_stmt.offset(offset).limit(self.list_per_page)

        rows = list(session.scalars(data_stmt).unique().all())
        return rows, filtered_total, overall_total

    def get_filter_choices(self, session: Session) -> List[Dict[str, Any]]:
        """Compute distinct filter options for the right-hand Django Admin FILTER sidebar."""
        sections: List[Dict[str, Any]] = []
        for spec in self.list_filter:
            if spec.is_boolean:
                choices = [("1", "예 (확인됨)"), ("0", "아니오 (미확인)")]
            elif spec.related_model is not None:
                related_rows = session.scalars(select(spec.related_model).order_by(spec.related_model.id)).all()
                choices = [
                    (str(getattr(row, "id")), str(getattr(row, spec.related_label_attr, row)))
                    for row in related_rows
                ]
            else:
                column = getattr(self.model, spec.field_name)
                distinct_vals = session.scalars(
                    select(column).where(column.is_not(None), column != "").distinct().order_by(asc(column)).limit(30)
                ).all()
                choices = [(str(val), str(val)) for val in distinct_vals]

            sections.append(
                {
                    "field_name": spec.field_name,
                    "title": spec.title,
                    "choices": choices,
                }
            )
        return sections

    def get_object_by_pk(self, session: Session, pk: int) -> Optional[Any]:
        """Fetch a single object with configured relationships eagerly loaded."""
        stmt = self.get_base_select().where(getattr(self.model, self.pk_attr) == pk)
        return session.scalars(stmt).unique().first()

    def get_objects_by_pks(self, session: Session, pks: List[int]) -> List[Any]:
        """Fetch multiple objects by primary keys in a single `IN` query."""
        if not pks:
            return []
        stmt = self.get_base_select().where(getattr(self.model, self.pk_attr).in_(pks))
        return list(session.scalars(stmt).unique().all())

    def get_cell_value(self, obj: Any, field_name: str) -> Any:
        """Resolve a changelist cell value from a custom formatter method or attribute."""
        formatter = getattr(self, f"display_{field_name}", None)
        if callable(formatter):
            return formatter(obj)
        return getattr(obj, field_name, "")

    def get_form_choices(self, session: Session) -> Dict[str, List[Tuple[int, str]]]:
        """Load foreign-key `<select>` dropdown choices for form fields and inlines."""
        choices: Dict[str, List[Tuple[int, str]]] = {}
        all_specs: List[FieldSpec] = list(self.form_fields)
        for inline in self.inlines:
            all_specs.extend(inline.fields)

        for spec in all_specs:
            if spec.related_model is not None and spec.name not in choices:
                rows = session.scalars(select(spec.related_model).order_by(spec.related_model.id)).all()
                choices[spec.name] = [(int(row.id), str(row)) for row in rows]
        return choices

    def get_inline_rows(self, session: Session, parent_obj: Any) -> List[Dict[str, Any]]:
        """Load child rows for all configured `TabularInline` definitions."""
        parent_pk = getattr(parent_obj, self.pk_attr)
        inline_blocks: List[Dict[str, Any]] = []
        for inline in self.inlines:
            fk_col = getattr(inline.model, inline.fk_field)
            order_col = getattr(inline.model, inline.row_pk_attr)
            stmt = select(inline.model).where(fk_col == parent_pk).order_by(asc(order_col))
            rows = list(session.scalars(stmt).all())
            inline_blocks.append({"inline": inline, "rows": rows})
        return inline_blocks

    def apply_form_data(
        self,
        *,
        instance: Any,
        form_data: Dict[str, Any],
        security_service: SecurityService,
        is_create: bool,
    ) -> List[str]:
        """Validate and apply submitted form values to an ORM entity.

        Returns:
            List of validation error strings (empty if valid).
        """
        from decimal import Decimal, InvalidOperation

        errors: List[str] = []
        for spec in self.form_fields:
            if spec.readonly:
                continue

            raw = form_data.get(spec.name)
            if spec.input_type == "checkbox":
                setattr(instance, spec.name, raw in ("on", "true", "True", "1", True))
                continue

            value = raw.strip() if isinstance(raw, str) else raw

            if spec.sensitive and not is_create and not value:
                continue

            if spec.required and not value:
                errors.append(f"'{spec.label}' 필드는 필수 입력 항목입니다.")
                continue

            if spec.input_type in ("select", "number"):
                if value in (None, ""):
                    setattr(instance, spec.name, None)
                else:
                    try:
                        setattr(instance, spec.name, int(value))
                    except ValueError:
                        errors.append(f"'{spec.label}' 필드는 유효한 정수여야 합니다.")
                continue

            if spec.input_type == "decimal":
                if value in (None, ""):
                    setattr(instance, spec.name, None)
                else:
                    try:
                        setattr(instance, spec.name, Decimal(str(value)))
                    except InvalidOperation:
                        errors.append(f"'{spec.label}' 필드는 유효한 숫자여야 합니다.")
                continue

            transformed = self.transform_field_value(spec.name, value or "", security_service)
            setattr(instance, spec.name, transformed)

        self.post_apply_form_data(instance=instance, form_data=form_data, security_service=security_service)
        return errors

    def post_apply_form_data(
        self,
        *,
        instance: Any,
        form_data: Dict[str, Any],
        security_service: SecurityService,
    ) -> None:
        """Hook called after standard field binding for derived columns (e.g., blind index)."""
        return None

    def transform_field_value(
        self,
        field_name: str,
        value: str,
        security_service: SecurityService,
    ) -> str:
        """Hook allowing subclasses to encrypt PII or hash passwords before persistence."""
        return value

    def describe_cascade_impact(self, session: Session, objects: List[Any]) -> Dict[str, int]:
        """Summarize objects (and FK child rows) that will be removed upon deletion."""
        summary: Dict[str, int] = {self.verbose_name_plural: len(objects)}
        if not objects or not self.inlines:
            return summary

        pks = [int(getattr(obj, self.pk_attr)) for obj in objects]
        for inline in self.inlines:
            fk_col = getattr(inline.model, inline.fk_field)
            child_count = int(
                session.scalar(select(func.count()).select_from(inline.model).where(fk_col.in_(pks))) or 0
            )
            if child_count > 0:
                summary[inline.verbose_name_plural] = child_count
        return summary

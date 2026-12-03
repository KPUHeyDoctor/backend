"""Django-style `AdminSite` registry and FastAPI router controller."""

from __future__ import annotations

from collections import OrderedDict
import math
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.admin.auth import AdminAuthenticator, AdminSession
from app.admin.base import ModelAdmin, RecentActionsStore, TabularInline
from app.api.dependencies import get_db_session
from app.core.config import Settings
from app.core.security import SecurityService
from app.models.entities import Department, Doctor, Enterprise, Hospital, Region, Reservation, User

ADMIN_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = ADMIN_DIR / "templates"
STATIC_DIR = ADMIN_DIR / "static"


class AdminSite:
    """Django `admin.AdminSite` equivalent mounted on FastAPI under `/admin`.

    Provides:
        * Session-cookie + CSRF authenticated login/logout
        * Dashboard index with KPI summary cards, grouped app/model tables, and Recent Actions
        * Full table changelist CRUD (search, right-sidebar filters, sorting, pagination, bulk actions)
        * Add/change forms with Django submit buttons (`Save`, `Save and add another`, `Save and continue`)
        * `TabularInline` child record management inside parent edit views
        * Single and bulk delete confirmation screens executed inside atomic DB transactions
        * JSON summary statistics API (`/api/admin/stats/summary`)
    """

    def __init__(
        self,
        *,
        settings: Settings,
        security_service: SecurityService,
        site_header: str = "HeyDoctor administration",
        site_title: str = "HeyDoctor site admin",
        index_title: str = "Site administration",
    ) -> None:
        """Initialize the admin site, templates, authenticator, and registry."""
        self.settings = settings
        self.security_service = security_service
        self.site_header = site_header
        self.site_title = site_title
        self.index_title = index_title

        self.authenticator = AdminAuthenticator(settings)
        self.recent_actions = RecentActionsStore(max_entries=30)
        self.templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
        self._registry: "OrderedDict[str, ModelAdmin]" = OrderedDict()

        self.router = APIRouter(tags=["Admin"])
        self._register_routes()

    def register(self, model_admin: ModelAdmin) -> None:
        """Register a `ModelAdmin` instance by its URL slug."""
        self._registry[model_admin.slug] = model_admin

    def register_many(self, model_admins: List[ModelAdmin]) -> None:
        """Register multiple `ModelAdmin` instances in display order."""
        for admin in model_admins:
            self.register(admin)

    def mount_to(self, app: FastAPI) -> None:
        """Mount static assets and register admin routes onto a FastAPI app."""
        app.mount("/admin/static", StaticFiles(directory=str(STATIC_DIR)), name="admin_static")
        app.include_router(self.router)

    def _get_model_admin(self, slug: str) -> ModelAdmin:
        """Resolve a registered `ModelAdmin` or raise 404."""
        admin = self._registry.get(slug)
        if admin is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Admin model not found.")
        return admin

    def _grouped_apps(self) -> List[Dict[str, Any]]:
        """Group registered models by `app_label` for Django index & nav sidebar."""
        groups: "OrderedDict[str, List[ModelAdmin]]" = OrderedDict()
        for admin in self._registry.values():
            groups.setdefault(admin.app_label, []).append(admin)
        return [{"app_label": label, "models": models} for label, models in groups.items()]

    def _compute_stats(self, session: Session) -> Dict[str, int]:
        """Compute KPI summary statistics using lightweight SQL `COUNT` queries."""
        hospital_count = int(session.scalar(select(func.count(Hospital.id))) or 0)
        department_count = int(session.scalar(select(func.count(Department.id))) or 0)
        user_count = int(session.scalar(select(func.count(User.id))) or 0)
        enterprise_count = int(session.scalar(select(func.count(Enterprise.id))) or 0)
        doctor_count = int(session.scalar(select(func.count(Doctor.id))) or 0)
        reservation_total = int(session.scalar(select(func.count(Reservation.id))) or 0)
        reservation_confirmed = int(
            session.scalar(
                select(func.count(Reservation.id)).where(Reservation.is_confirmed.is_(True))
            )
            or 0
        )
        return {
            "hospitals": hospital_count,
            "departments": department_count,
            "users": user_count,
            "enterprises": enterprise_count,
            "doctors": doctor_count,
            "reservations_total": reservation_total,
            "reservations_confirmed": reservation_confirmed,
            "reservations_pending": max(0, reservation_total - reservation_confirmed),
        }

    def _base_context(
        self,
        request: Request,
        admin_session: Optional[AdminSession],
        *,
        title: str,
        active_slug: Optional[str] = None,
        flash_message: Optional[str] = None,
        flash_level: str = "success",
    ) -> Dict[str, Any]:
        """Build common Jinja2 template context using tamper-proof signed flash cookies."""
        cookie_msg, cookie_level = self.authenticator.read_flash_cookie(request)
        msg = flash_message if flash_message is not None else cookie_msg
        raw_level = flash_level if flash_message is not None else cookie_level
        safe_level = (
            raw_level if raw_level in self.authenticator.ALLOWED_FLASH_LEVELS else "info"
        )
        return {
            "request": request,
            "site_header": self.site_header,
            "site_title": self.site_title,
            "index_title": self.index_title,
            "title": title,
            "admin_user": admin_session.username if admin_session else None,
            "csrf_token": admin_session.csrf_token if admin_session else "",
            "app_groups": self._grouped_apps(),
            "active_slug": active_slug,
            "flash_message": msg,
            "flash_level": safe_level,
        }

    def _render_template(
        self,
        request: Request,
        template_name: str,
        context: Dict[str, Any],
        *,
        status_code: int = 200,
    ) -> Response:
        """Render an admin template and consume any one-time signed flash cookie."""
        response = self.templates.TemplateResponse(
            request,
            template_name,
            context,
            status_code=status_code,
        )
        if self.authenticator.FLASH_COOKIE in request.cookies:
            self.authenticator.clear_flash_cookie(response)
        return response

    def _redirect_with_message(
        self,
        url: str,
        message: str,
        *,
        level: str = "success",
    ) -> RedirectResponse:
        """Redirect to a sanitized local `/admin` URL with a signed HttpOnly flash cookie."""
        safe_url = self.authenticator.sanitize_next_url(url)
        redirect = RedirectResponse(url=safe_url, status_code=status.HTTP_303_SEE_OTHER)
        self.authenticator.set_flash_cookie(redirect, message=message, level=level)
        return redirect

    def _require_admin_or_redirect(self, request: Request) -> Optional[AdminSession]:
        """Return active `AdminSession` or None if unauthenticated."""
        return self.authenticator.get_session(request)

    def _login_redirect(self, request: Request) -> RedirectResponse:
        """Redirect unauthenticated browser requests to `/admin/login?next=...`."""
        next_path = request.url.path
        if request.url.query:
            next_path = f"{next_path}?{request.url.query}"
        safe_next = self.authenticator.sanitize_next_url(next_path)
        return RedirectResponse(
            url=f"/admin/login?{urlencode({'next': safe_next})}",
            status_code=status.HTTP_303_SEE_OTHER,
        )

    def _assert_csrf(self, admin_session: AdminSession, token: Optional[str]) -> None:
        """Raise HTTP 403 if a POST form lacks a valid session CSRF token."""
        if not self.authenticator.verify_csrf(admin_session, token):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF verification failed.",
            )

    @staticmethod
    def _build_query_url(base_path: str, params: Dict[str, Any]) -> str:
        """Construct a clean URL keeping only non-empty query parameters."""
        filtered = {k: str(v) for k, v in params.items() if v not in (None, "", False)}
        return f"{base_path}?{urlencode(filtered)}" if filtered else base_path

    def _save_inline_submissions(
        self,
        *,
        session: Session,
        parent_admin: ModelAdmin,
        parent_obj: Any,
        form_data: Dict[str, Any],
    ) -> None:
        """Process inline additions and deletions submitted alongside a parent change form."""
        parent_pk = int(getattr(parent_obj, parent_admin.pk_attr))

        for inline in parent_admin.inlines:
            prefix = f"inline_{inline.target_slug or inline.model.__tablename__}"
            pk_col = getattr(inline.model, inline.row_pk_attr)

            # 1) Handle checked inline delete boxes
            delete_prefix = f"{prefix}_delete_"
            delete_ids: List[int] = []
            for key, val in form_data.items():
                if key.startswith(delete_prefix) and val in ("on", "1", "true"):
                    try:
                        delete_ids.append(int(key[len(delete_prefix) :]))
                    except ValueError:
                        continue
            if delete_ids:
                fk_col = getattr(inline.model, inline.fk_field)
                children = session.scalars(
                    select(inline.model).where(
                        fk_col == parent_pk,
                        pk_col.in_(delete_ids),
                    )
                ).all()
                for child in children:
                    session.delete(child)

            # 2) Handle optional new inline row creation
            new_values: Dict[str, Any] = {}
            has_any_new_input = False
            for spec in inline.fields:
                raw = form_data.get(f"{prefix}_new_{spec.name}")
                if spec.input_type == "checkbox":
                    new_values[spec.name] = raw in ("on", "1", "true")
                    if new_values[spec.name]:
                        has_any_new_input = True
                else:
                    cleaned = raw.strip() if isinstance(raw, str) else ""
                    new_values[spec.name] = cleaned
                    if cleaned:
                        has_any_new_input = True

            if has_any_new_input:
                missing_required = any(
                    spec.required and not new_values.get(spec.name)
                    for spec in inline.fields
                    if spec.input_type != "checkbox"
                )
                if not missing_required:
                    child_obj = inline.model()
                    setattr(child_obj, inline.fk_field, parent_pk)
                    for spec in inline.fields:
                        val = new_values.get(spec.name)
                        if spec.input_type in ("select", "number"):
                            setattr(child_obj, spec.name, int(val) if val else None)
                        else:
                            setattr(child_obj, spec.name, val)
                    session.add(child_obj)

    def _register_routes(self) -> None:
        """Bind all Django-style Admin HTML views and JSON summary API routes."""

        @self.router.get("/api/v1/admin/stats/summary")
        def admin_stats_summary(
            request: Request,
            session: Session = Depends(get_db_session),
        ) -> JSONResponse:
            """Return database KPI statistics for authenticated admin sessions."""
            admin_session = self._require_admin_or_redirect(request)
            if admin_session is None:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin login required.")
            return JSONResponse(content=self._compute_stats(session))

        @self.router.get("/admin/login", response_class=HTMLResponse)
        def admin_login_page(request: Request) -> Response:
            """Render the Django Admin login page."""
            if self._require_admin_or_redirect(request) is not None:
                return RedirectResponse(url="/admin/", status_code=status.HTTP_303_SEE_OTHER)

            next_url = self.authenticator.sanitize_next_url(request.query_params.get("next"))
            ctx = self._base_context(request, None, title="Log in")
            ctx.update({"next_url": next_url, "error": None})
            response = self.templates.TemplateResponse(request, "login.html", ctx)
            login_csrf = self.authenticator.issue_login_csrf(response)
            # Re-render with bound login CSRF token in hidden input
            ctx["login_csrf_token"] = login_csrf
            rendered = self.templates.TemplateResponse(request, "login.html", ctx)
            for header_key, header_val in response.raw_headers:
                if header_key.lower() == b"set-cookie":
                    rendered.raw_headers.append((header_key, header_val))
            return rendered

        @self.router.post("/admin/login", response_class=HTMLResponse)
        async def admin_login_submit(request: Request) -> Response:
            """Validate credentials & login CSRF token and start an admin session."""
            form = await request.form()
            username = str(form.get("username") or "")
            password = str(form.get("password") or "")
            submitted_csrf = str(form.get("csrf_token") or "")
            next_url = self.authenticator.sanitize_next_url(str(form.get("next") or "/admin/"))

            if not self.authenticator.verify_login_csrf(request, submitted_csrf):
                ctx = self._base_context(request, None, title="Log in")
                ctx.update({"next_url": next_url, "error": "보안 토큰(CSRF) 검증에 실패했습니다. 다시 시도해 주세요."})
                tmp = Response()
                ctx["login_csrf_token"] = self.authenticator.issue_login_csrf(tmp)
                rendered = self.templates.TemplateResponse(request, "login.html", ctx, status_code=403)
                for header_key, header_val in tmp.raw_headers:
                    if header_key.lower() == b"set-cookie":
                        rendered.raw_headers.append((header_key, header_val))
                return rendered

            if not self.authenticator.verify_credentials(username=username, password=password):
                ctx = self._base_context(request, None, title="Log in")
                ctx.update(
                    {
                        "next_url": next_url,
                        "username": username,
                        "error": "올바른 관리자 아이디와 비밀번호를 입력해 주세요.",
                    }
                )
                tmp = Response()
                ctx["login_csrf_token"] = self.authenticator.issue_login_csrf(tmp)
                rendered = self.templates.TemplateResponse(request, "login.html", ctx, status_code=401)
                for header_key, header_val in tmp.raw_headers:
                    if header_key.lower() == b"set-cookie":
                        rendered.raw_headers.append((header_key, header_val))
                return rendered

            redirect = RedirectResponse(url=next_url, status_code=status.HTTP_303_SEE_OTHER)
            self.authenticator.create_session_cookie(redirect, username=username.strip())
            redirect.delete_cookie(key=self.authenticator.LOGIN_CSRF_COOKIE, path="/admin")
            return redirect

        @self.router.post("/admin/logout")
        async def admin_logout(request: Request) -> Response:
            """Log out the current admin user after verifying CSRF token."""
            admin_session = self._require_admin_or_redirect(request)
            if admin_session is not None:
                form = await request.form()
                self._assert_csrf(admin_session, str(form.get("csrf_token") or ""))
            redirect = RedirectResponse(url="/admin/login", status_code=status.HTTP_303_SEE_OTHER)
            self.authenticator.clear_session_cookie(redirect)
            return redirect

        @self.router.get("/admin", response_class=HTMLResponse)
        @self.router.get("/admin/", response_class=HTMLResponse)
        def admin_index(
            request: Request,
            session: Session = Depends(get_db_session),
        ) -> Response:
            """Render the Django Admin dashboard index with KPI cards and Recent Actions."""
            admin_session = self._require_admin_or_redirect(request)
            if admin_session is None:
                return self._login_redirect(request)

            stats = self._compute_stats(session)
            ctx = self._base_context(request, admin_session, title=self.index_title)
            ctx.update(
                {
                    "stats": stats,
                    "recent_actions": self.recent_actions.list_recent(),
                }
            )
            return self._render_template(request, "index.html", ctx)

        @self.router.get("/admin/{slug}/", response_class=HTMLResponse)
        @self.router.get("/admin/{slug}", response_class=HTMLResponse)
        def admin_changelist(
            slug: str,
            request: Request,
            session: Session = Depends(get_db_session),
        ) -> Response:
            """Render the Django changelist table with search, filters, sorting, and pagination."""
            admin_session = self._require_admin_or_redirect(request)
            if admin_session is None:
                return self._login_redirect(request)

            model_admin = self._get_model_admin(slug)
            q = request.query_params.get("q", "").strip()
            ordering = request.query_params.get("o", model_admin.default_ordering)
            show_all = request.query_params.get("all") == "1"
            try:
                page = max(1, int(request.query_params.get("p", "1")))
            except ValueError:
                page = 1

            active_filters: Dict[str, str] = {}
            for spec in model_admin.list_filter:
                val = request.query_params.get(spec.field_name, "")
                if val != "":
                    active_filters[spec.field_name] = val

            rows, filtered_total, overall_total = model_admin.query_changelist(
                session,
                search_query=q,
                filters=active_filters,
                ordering=ordering,
                page=page,
                show_all=show_all,
            )
            total_pages = max(1, math.ceil(filtered_total / model_admin.list_per_page))
            filter_sections = model_admin.get_filter_choices(session)

            base_params: Dict[str, Any] = {"q": q, "o": ordering, **active_filters}
            base_url = f"/admin/{slug}/"

            headers = []
            current_sort_col = ordering.lstrip("-")
            current_sort_desc = ordering.startswith("-")
            for attr_name, label in model_admin.list_display:
                sortable = attr_name in model_admin.sortable_fields
                next_order = f"-{attr_name}" if (current_sort_col == attr_name and not current_sort_desc) else attr_name
                sort_url = self._build_query_url(base_url, {**base_params, "o": next_order}) if sortable else None
                headers.append(
                    {
                        "attr": attr_name,
                        "label": label,
                        "sortable": sortable,
                        "is_sorted": sortable and current_sort_col == attr_name,
                        "is_desc": current_sort_desc,
                        "sort_url": sort_url,
                    }
                )

            table_rows = []
            for row in rows:
                pk_val = getattr(row, model_admin.pk_attr)
                cells = []
                for attr_name, _ in model_admin.list_display:
                    raw_val = model_admin.get_cell_value(row, attr_name)
                    cells.append(
                        {
                            "attr": attr_name,
                            "value": raw_val,
                            "is_bool": isinstance(raw_val, bool),
                            "is_link": attr_name in model_admin.list_display_links,
                        }
                    )
                table_rows.append({"pk": pk_val, "repr": str(row), "cells": cells})

            for section in filter_sections:
                fname = section["field_name"]
                all_params = {k: v for k, v in base_params.items() if k != fname}
                section["all_url"] = self._build_query_url(base_url, all_params)
                section["selected"] = active_filters.get(fname, "")
                section["options"] = [
                    {
                        "value": val,
                        "label": lbl,
                        "selected": active_filters.get(fname) == val,
                        "url": self._build_query_url(base_url, {**all_params, fname: val}),
                    }
                    for val, lbl in section["choices"]
                ]

            page_links = [
                {
                    "num": p,
                    "current": p == page and not show_all,
                    "url": self._build_query_url(base_url, {**base_params, "p": p}),
                }
                for p in range(1, total_pages + 1)
            ]

            ctx = self._base_context(
                request,
                admin_session,
                title=f"Select {model_admin.verbose_name} to change",
                active_slug=slug,
            )
            ctx.update(
                {
                    "model_admin": model_admin,
                    "headers": headers,
                    "table_rows": table_rows,
                    "search_query": q,
                    "ordering": ordering,
                    "active_filters": active_filters,
                    "filter_sections": filter_sections,
                    "actions": model_admin.get_actions(),
                    "filtered_total": filtered_total,
                    "overall_total": overall_total,
                    "page": page,
                    "total_pages": total_pages,
                    "page_links": page_links,
                    "show_all": show_all,
                    "show_all_url": self._build_query_url(base_url, {**base_params, "all": "1"}),
                    "clear_url": base_url,
                }
            )
            return self._render_template(request, "changelist.html", ctx)

        @self.router.post("/admin/{slug}/action", response_class=HTMLResponse)
        async def admin_bulk_action(
            slug: str,
            request: Request,
            session: Session = Depends(get_db_session),
        ) -> Response:
            """Execute Django bulk actions (`delete_selected` or custom actions) atomically."""
            admin_session = self._require_admin_or_redirect(request)
            if admin_session is None:
                return self._login_redirect(request)

            model_admin = self._get_model_admin(slug)
            form = await request.form()
            self._assert_csrf(admin_session, str(form.get("csrf_token") or ""))

            action_name = str(form.get("action") or "")
            raw_ids = form.getlist("_selected_action")
            selected_pks: List[int] = []
            for raw_id in raw_ids:
                try:
                    selected_pks.append(int(str(raw_id)))
                except ValueError:
                    continue

            if not action_name or not selected_pks:
                return self._redirect_with_message(
                    f"/admin/{slug}/",
                    "실행할 작업과 대상 항목을 하나 이상 선택해 주세요.",
                    level="warning",
                )

            action = model_admin.get_action(action_name)
            if action is None:
                return self._redirect_with_message(
                    f"/admin/{slug}/",
                    "지원하지 않는 작업입니다.",
                    level="error",
                )

            targets = model_admin.get_objects_by_pks(session, selected_pks)
            if not targets:
                return self._redirect_with_message(
                    f"/admin/{slug}/",
                    "선택한 항목을 찾을 수 없습니다.",
                    level="warning",
                )

            if action.name == "delete_selected":
                if form.get("confirm_delete") != "yes":
                    impact = model_admin.describe_cascade_impact(session, targets)
                    ctx = self._base_context(
                        request,
                        admin_session,
                        title="Are you sure?",
                        active_slug=slug,
                    )
                    ctx.update(
                        {
                            "model_admin": model_admin,
                            "objects": [{"pk": getattr(obj, model_admin.pk_attr), "repr": str(obj)} for obj in targets],
                            "impact": impact,
                            "is_bulk": True,
                            "action_url": f"/admin/{slug}/action",
                            "selected_pks": selected_pks,
                        }
                    )
                    return self.templates.TemplateResponse(request, "delete_confirm.html", ctx)

                deleted_reprs = [(int(getattr(obj, model_admin.pk_attr)), str(obj)) for obj in targets]
                for obj in targets:
                    session.delete(obj)
                session.commit()
                for pk_val, obj_repr in deleted_reprs:
                    self.recent_actions.record(
                        action_type="delete",
                        model_slug=slug,
                        model_label=model_admin.verbose_name,
                        object_id=pk_val,
                        object_repr=obj_repr,
                        username=admin_session.username,
                    )
                return self._redirect_with_message(
                    f"/admin/{slug}/",
                    f"{len(deleted_reprs)}건의 {model_admin.verbose_name} 항목을 성공적으로 삭제했습니다.",
                )

            if action.handler is not None:
                affected, msg = action.handler(session, targets)
                session.commit()
                for obj in targets[:5]:
                    self.recent_actions.record(
                        action_type="change",
                        model_slug=slug,
                        model_label=model_admin.verbose_name,
                        object_id=int(getattr(obj, model_admin.pk_attr)),
                        object_repr=str(obj),
                        username=admin_session.username,
                    )
                return self._redirect_with_message(f"/admin/{slug}/", msg or f"{affected}건 처리 완료")

            return self._redirect_with_message(f"/admin/{slug}/", "작업을 완료했습니다.")

        @self.router.get("/admin/{slug}/add", response_class=HTMLResponse)
        def admin_add_form(
            slug: str,
            request: Request,
            session: Session = Depends(get_db_session),
        ) -> Response:
            """Render the Django Admin add-object form."""
            admin_session = self._require_admin_or_redirect(request)
            if admin_session is None:
                return self._login_redirect(request)

            model_admin = self._get_model_admin(slug)
            ctx = self._base_context(
                request,
                admin_session,
                title=f"Add {model_admin.verbose_name}",
                active_slug=slug,
            )
            ctx.update(
                {
                    "model_admin": model_admin,
                    "is_create": True,
                    "obj": None,
                    "form_values": {},
                    "field_choices": model_admin.get_form_choices(session),
                    "inline_blocks": [],
                    "errors": [],
                }
            )
            return self._render_template(request, "change_form.html", ctx)

        @self.router.post("/admin/{slug}/add", response_class=HTMLResponse)
        async def admin_add_submit(
            slug: str,
            request: Request,
            session: Session = Depends(get_db_session),
        ) -> Response:
            """Validate and persist a newly created ORM object via Django Admin."""
            admin_session = self._require_admin_or_redirect(request)
            if admin_session is None:
                return self._login_redirect(request)

            model_admin = self._get_model_admin(slug)
            form = await request.form()
            form_dict = {key: form.get(key) for key in form.keys()}
            self._assert_csrf(admin_session, str(form_dict.get("csrf_token") or ""))

            instance = model_admin.model()
            errors = model_admin.apply_form_data(
                instance=instance,
                form_data=form_dict,
                security_service=self.security_service,
                is_create=True,
            )
            if errors:
                ctx = self._base_context(
                    request,
                    admin_session,
                    title=f"Add {model_admin.verbose_name}",
                    active_slug=slug,
                )
                ctx.update(
                    {
                        "model_admin": model_admin,
                        "is_create": True,
                        "obj": None,
                        "form_values": form_dict,
                        "field_choices": model_admin.get_form_choices(session),
                        "inline_blocks": [],
                        "errors": errors,
                    }
                )
                return self.templates.TemplateResponse(request, "change_form.html", ctx, status_code=400)

            session.add(instance)
            session.flush()
            new_pk = int(getattr(instance, model_admin.pk_attr))
            session.commit()

            self.recent_actions.record(
                action_type="add",
                model_slug=slug,
                model_label=model_admin.verbose_name,
                object_id=new_pk,
                object_repr=str(instance),
                username=admin_session.username,
            )

            msg = f"{model_admin.verbose_name} '{instance}' 항목이 성공적으로 추가되었습니다."
            if "_addanother" in form_dict:
                return self._redirect_with_message(f"/admin/{slug}/add", msg)
            if "_continue" in form_dict:
                return self._redirect_with_message(f"/admin/{slug}/{new_pk}/change", msg)
            return self._redirect_with_message(f"/admin/{slug}/", msg)

        @self.router.get("/admin/{slug}/{pk}/change", response_class=HTMLResponse)
        def admin_change_form(
            slug: str,
            pk: int,
            request: Request,
            session: Session = Depends(get_db_session),
        ) -> Response:
            """Render the Django Admin change form including configured TabularInlines."""
            admin_session = self._require_admin_or_redirect(request)
            if admin_session is None:
                return self._login_redirect(request)

            model_admin = self._get_model_admin(slug)
            obj = model_admin.get_object_by_pk(session, pk)
            if obj is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Object not found.")

            form_values = {
                spec.name: ("" if spec.sensitive else getattr(obj, spec.name, ""))
                for spec in model_admin.form_fields
            }
            ctx = self._base_context(
                request,
                admin_session,
                title=f"Change {model_admin.verbose_name}",
                active_slug=slug,
            )
            ctx.update(
                {
                    "model_admin": model_admin,
                    "is_create": False,
                    "obj": obj,
                    "obj_pk": pk,
                    "obj_repr": str(obj),
                    "form_values": form_values,
                    "field_choices": model_admin.get_form_choices(session),
                    "inline_blocks": model_admin.get_inline_rows(session, obj),
                    "errors": [],
                }
            )
            return self._render_template(request, "change_form.html", ctx)

        @self.router.post("/admin/{slug}/{pk}/change", response_class=HTMLResponse)
        async def admin_change_submit(
            slug: str,
            pk: int,
            request: Request,
            session: Session = Depends(get_db_session),
        ) -> Response:
            """Persist updates to an existing ORM entity and its inline child rows atomically."""
            admin_session = self._require_admin_or_redirect(request)
            if admin_session is None:
                return self._login_redirect(request)

            model_admin = self._get_model_admin(slug)
            obj = model_admin.get_object_by_pk(session, pk)
            if obj is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Object not found.")

            form = await request.form()
            form_dict = {key: form.get(key) for key in form.keys()}
            self._assert_csrf(admin_session, str(form_dict.get("csrf_token") or ""))

            errors = model_admin.apply_form_data(
                instance=obj,
                form_data=form_dict,
                security_service=self.security_service,
                is_create=False,
            )
            if errors:
                ctx = self._base_context(
                    request,
                    admin_session,
                    title=f"Change {model_admin.verbose_name}",
                    active_slug=slug,
                )
                ctx.update(
                    {
                        "model_admin": model_admin,
                        "is_create": False,
                        "obj": obj,
                        "obj_pk": pk,
                        "obj_repr": str(obj),
                        "form_values": form_dict,
                        "field_choices": model_admin.get_form_choices(session),
                        "inline_blocks": model_admin.get_inline_rows(session, obj),
                        "errors": errors,
                    }
                )
                return self.templates.TemplateResponse(request, "change_form.html", ctx, status_code=400)

            self._save_inline_submissions(
                session=session,
                parent_admin=model_admin,
                parent_obj=obj,
                form_data=form_dict,
            )
            session.commit()

            self.recent_actions.record(
                action_type="change",
                model_slug=slug,
                model_label=model_admin.verbose_name,
                object_id=pk,
                object_repr=str(obj),
                username=admin_session.username,
            )

            msg = f"{model_admin.verbose_name} '{obj}' 항목이 성공적으로 수정되었습니다."
            if "_addanother" in form_dict:
                return self._redirect_with_message(f"/admin/{slug}/add", msg)
            if "_continue" in form_dict:
                return self._redirect_with_message(f"/admin/{slug}/{pk}/change", msg)
            return self._redirect_with_message(f"/admin/{slug}/", msg)

        @self.router.get("/admin/{slug}/{pk}/delete", response_class=HTMLResponse)
        def admin_delete_confirm_page(
            slug: str,
            pk: int,
            request: Request,
            session: Session = Depends(get_db_session),
        ) -> Response:
            """Render the Django `"Are you sure?"` single-object delete confirmation page."""
            admin_session = self._require_admin_or_redirect(request)
            if admin_session is None:
                return self._login_redirect(request)

            model_admin = self._get_model_admin(slug)
            obj = model_admin.get_object_by_pk(session, pk)
            if obj is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Object not found.")

            impact = model_admin.describe_cascade_impact(session, [obj])
            ctx = self._base_context(
                request,
                admin_session,
                title="Are you sure?",
                active_slug=slug,
            )
            ctx.update(
                {
                    "model_admin": model_admin,
                    "objects": [{"pk": pk, "repr": str(obj)}],
                    "impact": impact,
                    "is_bulk": False,
                    "action_url": f"/admin/{slug}/{pk}/delete",
                    "selected_pks": [pk],
                }
            )
            return self._render_template(request, "delete_confirm.html", ctx)

        @self.router.post("/admin/{slug}/{pk}/delete")
        async def admin_delete_execute(
            slug: str,
            pk: int,
            request: Request,
            session: Session = Depends(get_db_session),
        ) -> Response:
            """Delete a single object atomically after CSRF verification."""
            admin_session = self._require_admin_or_redirect(request)
            if admin_session is None:
                return self._login_redirect(request)

            model_admin = self._get_model_admin(slug)
            form = await request.form()
            self._assert_csrf(admin_session, str(form.get("csrf_token") or ""))

            obj = model_admin.get_object_by_pk(session, pk)
            if obj is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Object not found.")

            obj_repr = str(obj)
            session.delete(obj)
            session.commit()

            self.recent_actions.record(
                action_type="delete",
                model_slug=slug,
                model_label=model_admin.verbose_name,
                object_id=pk,
                object_repr=obj_repr,
                username=admin_session.username,
            )
            return self._redirect_with_message(
                f"/admin/{slug}/",
                f"{model_admin.verbose_name} '{obj_repr}' 항목이 성공적으로 삭제되었습니다.",
            )

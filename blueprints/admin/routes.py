# Маршруты: вход/выход, панель, CRUD (список, создание, правка, удаление), журнал
import logging
from datetime import datetime
from functools import wraps

from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError

from . import admin_bp, db, login_manager
from .forms import (CategoryForm, IssueForm, LoginForm, ProjectForm, UserForm)
from .models import (PRIORITIES, ROLES, STATUSES, ActionLog, Category, Issue,
                     Project, User)

PER_PAGE = 10
action_logger = logging.getLogger("admin_actions")

# Описание разделов панели: один набор обобщённых маршрутов обслуживает все таблицы.
ENTITIES = {
    "issues": dict(
        model=Issue, form=IssueForm, title="Ошибки", one="Ошибка",
        cols=[("ID", "id"), ("Заголовок", "title"), ("Проект", "project.name"),
              ("Категория", "category.name"), ("Статус", "status"),
              ("Приоритет", "priority"), ("Создана", "created_at")],
        search=["title", "description"],
        flt=dict(field="status", label="Статус", choices=STATUSES)),
    "projects": dict(
        model=Project, form=ProjectForm, title="Проекты", one="Проект",
        cols=[("ID", "id"), ("Название", "name"), ("Описание", "description")],
        search=["name", "description"], flt=None),
    "categories": dict(
        model=Category, form=CategoryForm, title="Категории", one="Категория",
        cols=[("ID", "id"), ("Название", "name")],
        search=["name"], flt=None),
    "users": dict(
        model=User, form=UserForm, title="Пользователи", one="Пользователь",
        cols=[("ID", "id"), ("Логин", "login"), ("ФИО", "full_name"),
              ("Email", "email"), ("Роль", "role"), ("Активен", "active")],
        search=["login", "full_name", "email"],
        flt=dict(field="role", label="Роль", choices=ROLES)),
    "log": dict(
        model=ActionLog, form=None, title="Журнал действий", one="Запись",
        cols=[("ID", "id"), ("Время", "created_at"), ("Кто", "user.login"),
              ("Действие", "action"), ("Раздел", "entity"),
              ("№ записи", "entity_id"), ("Подробности", "details")],
        search=["details", "entity"],
        flt=dict(field="action", label="Действие",
                 choices=["login", "logout", "create", "update", "delete"]),
        readonly=True),
}


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


@admin_bp.app_template_global()
def val(obj, path):
    """Значение поля по пути вида 'project.name' для таблиц в шаблонах."""
    for part in path.split("."):
        obj = getattr(obj, part, None)
        if obj is None:
            return "—"
    if isinstance(obj, bool):
        return "да" if obj else "нет"
    if isinstance(obj, datetime):
        return obj.strftime("%d.%m.%Y %H:%M")
    return obj


@admin_bp.app_context_processor
def inject_nav():
    return {"NAV": [(key, cfg["title"]) for key, cfg in ENTITIES.items()]}


def admin_required(fn):
    """Роль «администратор»: остальным пользователям — ошибка 403."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            abort(403)
        return fn(*args, **kwargs)
    return wrapper


def log_action(action, entity, entity_id=None, details=""):
    uid = current_user.id if current_user.is_authenticated else None
    db.session.add(ActionLog(user_id=uid, action=action, entity=entity,
                             entity_id=entity_id, details=(details or "")[:255]))
    db.session.commit()
    action_logger.info("user=%s action=%s entity=%s id=%s %s",
                       uid, action, entity, entity_id, details)


def get_cfg(ent):
    cfg = ENTITIES.get(ent)
    if cfg is None:
        abort(404)
    return cfg


def label_of(item):
    return str(getattr(item, "title", None) or getattr(item, "name", None)
               or getattr(item, "login", None) or item.id)


# ---------- вход и выход ----------
@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("admin.dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(login=form.login.data).first()
        if user and user.is_active and user.check_password(form.password.data):
            login_user(user)
            log_action("login", "users", user.id, user.login)
            flash("Добро пожаловать!", "success")
            return redirect(url_for("admin.dashboard"))
        flash("Неверный логин или пароль.", "error")
    elif request.method == "POST":
        flash("Проверьте введённые данные.", "error")
    return render_template("login.html", form=form)


@admin_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    log_action("logout", "users", current_user.id, current_user.login)
    logout_user()
    flash("Вы вышли из системы.", "info")
    return redirect(url_for("admin.login"))


# ---------- панель ----------
@admin_bp.route("/")
@login_required
@admin_required
def dashboard():
    by_status = dict(db.session.query(Issue.status, func.count(Issue.id))
                     .group_by(Issue.status).all())
    stats = [(s, by_status.get(s, 0)) for s in STATUSES]
    totals = [("Ошибок", Issue.query.count()), ("Проектов", Project.query.count()),
              ("Пользователей", User.query.count())]
    recent = ActionLog.query.order_by(ActionLog.id.desc()).limit(5).all()
    return render_template("admin/dashboard.html", stats=stats, totals=totals, recent=recent)


# ---------- CRUD ----------
@admin_bp.route("/<ent>/")
@login_required
@admin_required
def items(ent):
    cfg = get_cfg(ent)
    model = cfg["model"]
    q = request.args.get("q", "").strip()
    f = request.args.get("f", "")
    page = max(1, request.args.get("page", 1, type=int))
    query = model.query
    if q:
        like = f"%{q}%"
        query = query.filter(or_(*[getattr(model, c).ilike(like) for c in cfg["search"]]))
    if f and cfg["flt"]:
        query = query.filter(getattr(model, cfg["flt"]["field"]) == f)
    pagination = query.order_by(model.id.desc()).paginate(
        page=page, per_page=PER_PAGE, error_out=False)
    return render_template("admin/list.html", ent=ent, cfg=cfg,
                           pagination=pagination, q=q, f=f)


def _edit(ent, item_id=None):
    cfg = get_cfg(ent)
    if cfg.get("readonly"):
        abort(404)
    model = cfg["model"]
    item = db.get_or_404(model, item_id) if item_id else None
    form = cfg["form"](obj=item)
    form.obj_id = item.id if item else None
    if form.validate_on_submit():
        creating = item is None
        if creating:
            item = model()
        for field in form:
            if field.name not in ("csrf_token", "password"):
                setattr(item, field.name, field.data)
        if ent == "users" and form.password.data:
            item.set_password(form.password.data)
        if creating:
            db.session.add(item)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Не удалось сохранить: данные конфликтуют с уже существующими.", "error")
            return render_template("admin/form.html", ent=ent, cfg=cfg, form=form, item=None)
        log_action("create" if creating else "update", ent, item.id, label_of(item))
        flash("Запись добавлена." if creating else "Изменения сохранены.", "success")
        return redirect(url_for("admin.items", ent=ent))
    if request.method == "POST":
        flash("Проверьте форму: есть ошибки.", "error")
    return render_template("admin/form.html", ent=ent, cfg=cfg, form=form, item=item)


@admin_bp.route("/<ent>/new", methods=["GET", "POST"])
@login_required
@admin_required
def item_new(ent):
    return _edit(ent)


@admin_bp.route("/<ent>/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def item_edit(ent, item_id):
    return _edit(ent, item_id)


@admin_bp.route("/<ent>/<int:item_id>/delete", methods=["GET", "POST"])
@login_required
@admin_required
def item_delete(ent, item_id):
    cfg = get_cfg(ent)
    if cfg.get("readonly"):
        abort(404)
    item = db.get_or_404(cfg["model"], item_id)
    if ent == "users" and item.id == current_user.id:
        flash("Нельзя удалить самого себя.", "error")
        return redirect(url_for("admin.items", ent=ent))
    if request.method == "POST":
        name = label_of(item)
        try:
            db.session.delete(item)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Нельзя удалить: на запись ссылаются другие данные.", "error")
            return redirect(url_for("admin.items", ent=ent))
        log_action("delete", ent, item_id, name)
        flash("Запись удалена.", "success")
        return redirect(url_for("admin.items", ent=ent))
    return render_template("admin/confirm.html", ent=ent, cfg=cfg, item=item,
                           name=label_of(item))

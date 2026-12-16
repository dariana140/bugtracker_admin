# Формы WTForms (CSRF-токен добавляется автоматически) и проверка вводимых данных
from flask_wtf import FlaskForm
from wtforms import (BooleanField, PasswordField, SelectField, StringField,
                     TextAreaField)
from wtforms.validators import DataRequired, Email, Length, Optional, ValidationError

from .models import PRIORITIES, ROLES, STATUSES, Category, Project, User


class LoginForm(FlaskForm):
    login = StringField("Логин", validators=[DataRequired(), Length(min=3, max=50)])
    password = PasswordField("Пароль", validators=[DataRequired(), Length(min=3, max=128)])


class IssueForm(FlaskForm):
    title = StringField("Заголовок", validators=[DataRequired(), Length(max=200)])
    description = TextAreaField("Описание", validators=[Length(max=5000)])
    status = SelectField("Статус", choices=[(s, s) for s in STATUSES])
    priority = SelectField("Приоритет", choices=[(p, p) for p in PRIORITIES])
    project_id = SelectField("Проект", coerce=int)
    category_id = SelectField("Категория", coerce=int)
    reporter_id = SelectField("Автор", coerce=int)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.project_id.choices = [(p.id, p.name) for p in Project.query.order_by(Project.name)]
        self.category_id.choices = [(c.id, c.name) for c in Category.query.order_by(Category.name)]
        self.reporter_id.choices = [(u.id, u.login) for u in User.query.order_by(User.login)]


class ProjectForm(FlaskForm):
    name = StringField("Название", validators=[DataRequired(), Length(max=100)])
    description = TextAreaField("Описание", validators=[Length(max=2000)])


class CategoryForm(FlaskForm):
    name = StringField("Название", validators=[DataRequired(), Length(max=80)])


class UserForm(FlaskForm):
    obj_id = None  # id редактируемого пользователя (None при создании)

    login = StringField("Логин", validators=[DataRequired(), Length(min=3, max=50)])
    full_name = StringField("ФИО", validators=[Length(max=150)])
    email = StringField("Email", validators=[Optional(), Email(), Length(max=150)])
    role = SelectField("Роль", choices=[(r, r) for r in ROLES])
    active = BooleanField("Активен", default=True)
    password = PasswordField(
        "Пароль", validators=[Length(max=128)],
        description="При редактировании оставьте пустым, чтобы не менять пароль.")

    def validate_login(self, field):
        q = User.query.filter(User.login == field.data)
        if self.obj_id:
            q = q.filter(User.id != self.obj_id)
        if q.first():
            raise ValidationError("Такой логин уже занят.")

    def validate_password(self, field):
        if self.obj_id is None and not field.data:
            raise ValidationError("Для нового пользователя пароль обязателен.")
        if field.data and len(field.data) < 6:
            raise ValidationError("Пароль должен быть не короче 6 символов.")

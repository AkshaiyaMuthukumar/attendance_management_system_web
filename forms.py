from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import InputRequired, Length, ValidationError
from werkzeug.security import generate_password_hash
from app import User  # Import User model from app.py


# ------------------ Registration Form ------------------
class RegisterForm(FlaskForm):
    username = StringField(
        'Username',
        validators=[InputRequired(), Length(min=4, max=20)],
        render_kw={"placeholder": "Enter Username"}
    )

    password = PasswordField(
        'Password',
        validators=[InputRequired(), Length(min=4, max=20)],
        render_kw={"placeholder": "Enter Password"}
    )

    submit = SubmitField('Register')

    # Validate if username already exists
    def validate_username(self, username):
        existing_user = User.query.filter_by(username=username.data).first()
        if existing_user:
            raise ValidationError("That username already exists. Please choose another one.")


# ------------------ Login Form ------------------
class LoginForm(FlaskForm):
    username = StringField(
        'Username',
        validators=[InputRequired(), Length(min=4, max=20)],
        render_kw={"placeholder": "Enter Username"}
    )

    password = PasswordField(
        'Password',
        validators=[InputRequired(), Length(min=4, max=20)],
        render_kw={"placeholder": "Enter Password"}
    )

    submit = SubmitField('Login')

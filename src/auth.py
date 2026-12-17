"""Registro e inicio de sesión con Supabase Auth.

Se crea un cliente nuevo por operación: así nunca se comparte una sesión entre usuarios.
Solo se usa la clave 'anon' (pública); la contraseña jamás se guarda en esta aplicación.
"""
from __future__ import annotations

import re

from . import config

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class AuthError(Exception):
    """Error mostrable al usuario."""


def _client():
    from supabase import create_client
    return create_client(config.get("SUPABASE_URL"), config.get("SUPABASE_ANON_KEY"))


def _validate(email: str, password: str, check_length: bool):
    email = (email or "").strip().lower()
    if not EMAIL_RE.match(email):
        raise AuthError("Escribe un correo válido.")
    if check_length and len(password or "") < 8:
        raise AuthError("La contraseña debe tener al menos 8 caracteres.")
    if not password:
        raise AuthError("Escribe tu contraseña.")
    return email


def _friendly(exc: Exception) -> str:
    msg = str(exc).lower()
    if "invalid login" in msg or "invalid credentials" in msg:
        return "Correo o contraseña incorrectos."
    if "not confirmed" in msg:
        return "Confirma tu correo antes de iniciar sesión (revisa tu bandeja)."
    if "already registered" in msg or "already been registered" in msg:
        return "Ese correo ya está registrado. Inicia sesión."
    if "rate limit" in msg or "too many" in msg:
        return "Demasiados intentos. Espera unos minutos."
    if "password" in msg and ("weak" in msg or "least" in msg):
        return "La contraseña es demasiado débil."
    return "No se pudo completar la operación. Intenta de nuevo."


def _user_dict(user) -> dict:
    return {"id": str(user.id), "email": user.email}


def sign_up(email: str, password: str) -> dict:
    """Devuelve {'user': dict|None, 'message': str}. user=None si falta confirmar el correo."""
    email = _validate(email, password, check_length=True)
    try:
        res = _client().auth.sign_up({"email": email, "password": password})
    except Exception as exc:
        raise AuthError(_friendly(exc)) from exc
    if res.user is None:
        raise AuthError("No se pudo crear la cuenta.")
    if res.session is None:
        return {"user": None, "message": "Cuenta creada. Revisa tu correo para confirmarla y luego inicia sesión."}
    return {"user": _user_dict(res.user), "message": "Cuenta creada."}


def sign_in(email: str, password: str) -> dict:
    email = _validate(email, password, check_length=False)
    try:
        res = _client().auth.sign_in_with_password({"email": email, "password": password})
    except Exception as exc:
        raise AuthError(_friendly(exc)) from exc
    if res.user is None:
        raise AuthError("Correo o contraseña incorrectos.")
    return _user_dict(res.user)

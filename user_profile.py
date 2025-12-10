# user_profile.py
"""
Gestión del perfil persistente del usuario.
No almacena PIN ni claves privadas del DNIe.
Guarda solo fingerprint, nombre y claves públicas de Noise (si se generan).
"""

import json
import os
from pathlib import Path

# Carpeta por defecto en el home del usuario
PROFILE_DIR = Path.home() / ".dni_im"
PROFILE_FILE = PROFILE_DIR / "profile.json"
SESSION_FILE = PROFILE_DIR / "session.json"  # archivo temporal para sesión activa

def load_user_profile() -> dict | None:
    """
    Carga el perfil del usuario desde disco.
    Devuelve un diccionario con los datos o None si no existe.
    """
    if PROFILE_FILE.exists():
        try:
            with PROFILE_FILE.open("r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[!] Error cargando perfil: {e}")
            return None
    return None

def create_user_profile(username: str) -> dict:
    """
    Crea un perfil nuevo con el nombre de usuario proporcionado.
    Devuelve el diccionario del perfil.
    """
    PROFILE_DIR.mkdir(exist_ok=True)
    profile = {
        "username": username,
        "port": 9999  # Puerto por defecto; se puede cambiar al iniciar sesión
    }
    with PROFILE_FILE.open("w", encoding="utf-8") as f:
        json.dump(profile, f, indent=2)
    return profile

def save_user_profile(data: dict):
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    with PROFILE_FILE.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


def delete_user_profile():
    if PROFILE_FILE.exists():
        PROFILE_FILE.unlink()


def is_user_registered():
    return PROFILE_FILE.exists()


def delete_user_session():
    """Elimina la sesión activa pero mantiene perfil y contactos."""
    if SESSION_FILE.exists():
        SESSION_FILE.unlink()


def reset_profile():
    """Elimina todo perfil y sesión guardada (para reiniciar app si estaba corrupta)."""
    if PROFILE_FILE.exists():
        PROFILE_FILE.unlink()
    if SESSION_FILE.exists():
        SESSION_FILE.unlink()

import secrets
import string

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError


def generate_temp_password(length: int = 8, user=None) -> str:
    """Mot de passe aléatoire (8 caractères par défaut), validé par les règles Django."""
    alphabet = string.ascii_letters + string.digits
    for _ in range(400):
        pwd = ''.join(secrets.choice(alphabet) for _ in range(length))
        try:
            validate_password(pwd, user)
            return pwd
        except DjangoValidationError:
            continue
    for extra in range(4, 24):
        pwd = ''.join(secrets.choice(alphabet) for _ in range(length + extra))
        try:
            validate_password(pwd, user)
            return pwd
        except DjangoValidationError:
            continue
    pwd = secrets.token_urlsafe(24)
    validate_password(pwd, user)
    return pwd

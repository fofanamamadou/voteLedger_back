from collections.abc import Mapping, Sequence

from rest_framework import status
from rest_framework.exceptions import (
    AuthenticationFailed,
    ErrorDetail,
    MethodNotAllowed,
    NotAuthenticated,
    NotFound,
    ParseError,
    PermissionDenied,
    Throttled,
    UnsupportedMediaType,
    ValidationError,
)
from rest_framework.response import Response
from rest_framework.views import exception_handler


def _to_plain_data(value):
    if isinstance(value, ErrorDetail):
        return str(value)
    if isinstance(value, Mapping):
        return {key: _to_plain_data(item) for key, item in value.items()}
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
        return [_to_plain_data(item) for item in value]
    return value


def _extract_message(value):
    plain = _to_plain_data(value)
    if isinstance(plain, str):
        return plain
    if isinstance(plain, list):
        for item in plain:
            message = _extract_message(item)
            if message:
                return message
        return None
    if isinstance(plain, dict):
        for key in ('detail', 'non_field_errors'):
            if key in plain:
                message = _extract_message(plain[key])
                if message:
                    return message
        for item in plain.values():
            message = _extract_message(item)
            if message:
                return message
    return None


def _message_from_exception(exc, status_code):
    if isinstance(exc, ValidationError):
        return _extract_message(exc.detail) or 'Les données envoyées sont invalides.'
    if isinstance(exc, NotAuthenticated):
        return 'Authentification requise.'
    if isinstance(exc, PermissionDenied):
        return "Vous n’avez pas la permission d’effectuer cette action."
    if isinstance(exc, AuthenticationFailed):
        codes = exc.get_codes()
        if codes == 'no_active_account':
            return 'Identifiants incorrects.'
        return _extract_message(exc.detail) or 'Authentification requise.'
    if isinstance(exc, NotFound):
        return 'Ressource introuvable.'
    if isinstance(exc, MethodNotAllowed):
        return 'Méthode HTTP non autorisée.'
    if isinstance(exc, ParseError):
        return 'Le corps de la requête est invalide.'
    if isinstance(exc, UnsupportedMediaType):
        return 'Type de contenu non pris en charge.'
    if isinstance(exc, Throttled):
        return 'Trop de requêtes. Réessayez plus tard.'
    if status_code >= status.HTTP_500_INTERNAL_SERVER_ERROR:
        return 'Une erreur interne est survenue.'
    return 'Une erreur est survenue.'


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return response

    plain_errors = _to_plain_data(response.data)
    message = _message_from_exception(exc, response.status_code)
    should_override_detail = isinstance(
        exc,
        (
            NotAuthenticated,
            PermissionDenied,
            AuthenticationFailed,
            NotFound,
            MethodNotAllowed,
            ParseError,
            UnsupportedMediaType,
            Throttled,
        ),
    )

    payload = {
        'message': message,
        'status_code': response.status_code,
    }

    if isinstance(plain_errors, dict):
        if should_override_detail and 'detail' in plain_errors:
            plain_errors['detail'] = message
        payload['errors'] = plain_errors
        if 'detail' in plain_errors and isinstance(plain_errors['detail'], str):
            payload['detail'] = plain_errors['detail']
    elif plain_errors is not None:
        if should_override_detail and isinstance(plain_errors, str):
            plain_errors = message
        payload['errors'] = plain_errors
        if isinstance(plain_errors, str):
            payload['detail'] = plain_errors
    else:
        payload['detail'] = message

    response.data = payload
    return response

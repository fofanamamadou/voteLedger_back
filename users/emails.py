from django.conf import settings
from django.core.mail import send_mail


def send_account_created_email(user, plain_password: str) -> None:
    subject = 'Votre compte est activé (VoteLedger)'
    body = (
        f'Bonjour {user.first_name},\n\n'
        'Votre compte a été créé et activé par un administrateur.\n\n'
        f'Identifiant (e-mail) : {user.email}\n'
        f'Mot de passe temporaire : {plain_password}\n\n'
        'Connectez-vous, puis changez ce mot de passe depuis votre espace '
        '(changement de mot de passe) ou via « mot de passe oublié » si besoin.\n\n'
        'Cordialement,\n'
        "L'équipe"
    )
    send_mail(
        subject,
        body,
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        fail_silently=False,
    )


def send_password_reset_email(user, reset_link: str) -> None:
    subject = 'Réinitialisation de votre mot de passe'
    body = (
        f'Bonjour {user.first_name},\n\n'
        'Une demande de réinitialisation de mot de passe a été faite pour votre compte.\n'
        'Si vous êtes à l’origine de cette demande, ouvrez le lien ci-dessous '
        'pour choisir un nouveau mot de passe (lien à usage unique, durée limitée) :\n\n'
        f'{reset_link}\n\n'
        'Si vous n’êtes pas concerné, ignorez cet e-mail.\n\n'
        'Cordialement,\n'
        "L'équipe"
    )
    send_mail(
        subject,
        body,
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        fail_silently=False,
    )

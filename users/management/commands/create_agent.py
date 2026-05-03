from django.core.management.base import BaseCommand
from users.models import User

class Command(BaseCommand):
    help = 'Crée un nouvel utilisateur (agent) dans le système VoteLedger'

    def add_arguments(self, parser):
        parser.add_argument('email', type=str, help='Adresse email de l\'agent')
        parser.add_argument('password', type=str, help='Mot de passe de l\'agent')
        parser.add_argument('--first_name', type=str, default='', help='Prénom')
        parser.add_argument('--last_name', type=str, default='', help='Nom')
        parser.add_argument('--admin', action='store_true', help='Définir comme administrateur')

    def handle(self, *args, **options):
        email = options['email']
        password = options['password']
        first_name = options['first_name']
        last_name = options['last_name']
        is_admin = options['admin']

        if User.objects.filter(email=email).exists():
            self.stdout.write(self.style.ERROR(f'Erreur : Un utilisateur avec l\'email "{email}" existe déjà.'))
            return

        user = User.objects.create_user(
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            is_admin=is_admin,
            is_staff=is_admin  # Usually admins need staff access
        )

        role = "Administrateur" if is_admin else "Agent"
        self.stdout.write(self.style.SUCCESS(f'{role} créé avec succès : {email}'))

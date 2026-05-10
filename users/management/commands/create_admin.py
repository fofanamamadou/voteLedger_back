from django.core.management.base import BaseCommand
from users.models import User

class Command(BaseCommand):
    help = 'Crée un administrateur initial pour gérer les présidents'

    def add_arguments(self, parser):
        parser.add_argument('--email', type=str, help='Email de l\'admin', default='admin@voteledger.ml')
        parser.add_argument('--password', type=str, help='Mot de passe de l\'admin', default='Admin123!')

    def handle(self, *args, **options):
        email = options['email']
        password = options['password']

        if User.objects.filter(email=email).exists():
            self.stdout.write(self.style.WARNING(f'L\'administrateur {email} existe déjà.'))
            return

        user = User.objects.create_superuser(
            email=email,
            password=password,
            first_name='Admin',
            last_name='VoteLedger'
        )
        # S'assurer que le rôle est bien ADMIN
        user.role = 'ADMIN'
        user.save()

        self.stdout.write(self.style.SUCCESS(f'Administrateur créé avec succès !'))
        self.stdout.write(self.style.SUCCESS(f'Email : {email}'))
        self.stdout.write(self.style.SUCCESS(f'Mot de passe : {password}'))
        self.stdout.write(self.style.NOTICE('N\'oubliez pas de changer le mot de passe après la première connexion.'))

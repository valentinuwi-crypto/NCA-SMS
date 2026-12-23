from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Reset a user password (also reactivates the account).'

    def add_arguments(self, parser):
        parser.add_argument('username', help='Username of the account to update')
        parser.add_argument('password', help='New password')

    def handle(self, *args, **options):
        User = get_user_model()
        username = options['username']
        password = options['password']

        try:
            user = User.objects.get(username__iexact=username.strip())
        except User.DoesNotExist:
            raise CommandError(f'No user found with username {username!r}.')

        user.set_password(password)
        user.is_active = True
        user.save(update_fields=['password', 'is_active'])

        self.stdout.write(
            self.style.SUCCESS(f'Password updated for {user.username!r}. The account is active.')
        )

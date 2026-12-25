import os
from django.core.management.base import BaseCommand, CommandError
from accounts.models import AgroUser, Role, UserProfile


class Command(BaseCommand):
    help = 'Seeds default Admin and Staff accounts using explicit environment passwords if they do not exist yet.'

    def handle(self, *args, **options):
        if not AgroUser.objects.filter(role=Role.ADMIN).exists():
            admin_pw = os.environ.get('AGRO_ADMIN_PASSWORD', '').strip()
            if not admin_pw:
                raise CommandError(
                    'AGRO_ADMIN_PASSWORD environment variable is required to seed the Admin account.'
                )
            if len(admin_pw) < 6:
                raise CommandError('AGRO_ADMIN_PASSWORD must be at least 6 characters.')

            admin_user = AgroUser.objects.create_superuser(
                full_name='Agro Admin',
                password=admin_pw,
            )
            UserProfile.objects.create(
                user=admin_user,
                mobile_number='9000000001',
                village='Head Office',
                district='Hyderabad',
            )
            self.stdout.write(self.style.SUCCESS('Seeded Agro Admin account.'))

        if not AgroUser.objects.filter(role=Role.STAFF).exists():
            staff_pw = os.environ.get('AGRO_STAFF_PASSWORD', '').strip()
            if not staff_pw:
                raise CommandError(
                    'AGRO_STAFF_PASSWORD environment variable is required to seed the Staff account.'
                )
            if len(staff_pw) < 6:
                raise CommandError('AGRO_STAFF_PASSWORD must be at least 6 characters.')

            staff_user = AgroUser.objects.create_user(
                full_name='Agro Staff',
                password=staff_pw,
                role=Role.STAFF,
                is_staff=True,
            )
            UserProfile.objects.create(
                user=staff_user,
                mobile_number='9000000002',
                village='Field Office',
                district='Warangal',
            )
            self.stdout.write(self.style.SUCCESS('Seeded Agro Staff account.'))

        self.stdout.write(f'Total users in DB: {AgroUser.objects.count()}')

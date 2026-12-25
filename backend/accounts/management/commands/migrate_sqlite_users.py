import sqlite3
from pathlib import Path
from django.core.management.base import BaseCommand
from django.db import transaction
from accounts.models import AgroUser, Role, UserProfile


class Command(BaseCommand):
    help = 'Safely migrates users from the original SQLite database to Supabase PostgreSQL.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--sqlite-path',
            default=str(Path(__file__).resolve().parents[4] / 'data' / 'agro_assist.db'),
        )

    def handle(self, *args, **options):
        sqlite_path = options['sqlite_path']
        conn = sqlite3.connect(f'file:{sqlite_path}?mode=ro', uri=True)
        rows = conn.execute(
            'SELECT full_name, username_key, mobile_number, village, district, role FROM users'
        ).fetchall()
        conn.close()

        migrated = 0
        skipped = 0
        password_reset_required = 0

        for full_name, username_key, mobile, village, district, role in rows:
            if (
                AgroUser.objects.filter(username_key=username_key).exists()
                or UserProfile.objects.filter(mobile_number=mobile).exists()
            ):
                skipped += 1
                continue

            with transaction.atomic():
                # Node.js scrypt hashes (168 chars) exceed Django AbstractBaseUser.password (128 chars)
                # and use a different format; set an unusable password so a secure reset is required.
                user = AgroUser(
                    full_name=full_name,
                    username_key=username_key,
                    role=role,
                    must_change_password=True,
                    is_staff=(role in (Role.STAFF, Role.ADMIN)),
                    is_superuser=(role == Role.ADMIN),
                )
                user.set_unusable_password()
                user.save()

                UserProfile.objects.create(
                    user=user,
                    mobile_number=mobile,
                    village=village,
                    district=district,
                )
                migrated += 1
                password_reset_required += 1

        self.stdout.write(
            f'SQLite rows: {len(rows)} | Skipped (already in PostgreSQL): {skipped} | Migrated: {migrated} | Password reset required: {password_reset_required} | Total PostgreSQL users: {AgroUser.objects.count()}'
        )

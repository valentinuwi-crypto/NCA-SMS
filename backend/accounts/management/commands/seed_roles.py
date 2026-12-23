from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model


class Command(BaseCommand):
    help = 'Seed default Admin and Teacher users/roles for NCA-School-Management-System.'

    def handle(self, *args, **options):
        User = get_user_model()

        admin, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@nca.local',
                'role': 'ADMIN',
                'is_staff': True,
                'is_superuser': True,
                'first_name': 'System',
                'last_name': 'Admin',
            },
        )
        if created:
            admin.set_password('NcaAdmin2026')
            admin.save()
            self.stdout.write(self.style.SUCCESS('Created admin user (username: admin / password: NcaAdmin2026)'))
        else:
            updated = False
            if admin.role != 'ADMIN':
                admin.role = 'ADMIN'
                updated = True
            if not admin.is_staff or not admin.is_superuser:
                admin.is_staff = True
                admin.is_superuser = True
                updated = True
            if updated:
                admin.save()
            self.stdout.write('Admin user already exists; ensured role/staff flags.')

        teacher, created = User.objects.get_or_create(
            username='teacher',
            defaults={
                'email': 'teacher@nca.local',
                'role': 'TEACHER',
                'is_staff': False,
                'is_superuser': False,
                'first_name': 'Default',
                'last_name': 'Teacher',
            },
        )
        if created:
            teacher.set_password('NcaTeacher2026')
            teacher.save()
            self.stdout.write(self.style.SUCCESS('Created teacher user (username: teacher / password: NcaTeacher2026)'))
        else:
            if teacher.role != 'TEACHER':
                teacher.role = 'TEACHER'
                teacher.save()
            self.stdout.write('Teacher user already exists; ensured role.')

        self.stdout.write(self.style.WARNING('Change seeded passwords immediately in any non-local environment.'))

from django.core.management.base import BaseCommand
from booking.models import Session, DayType


class Command(BaseCommand):
    help = 'Setup default sessions and day types for pricing matrix'

    def handle(self, *args, **options):
        # Create default sessions
        sessions_data = [
            {
                'name': 'morning',
                'start_time': '06:00',
                'end_time': '12:00',
            },
            {
                'name': 'afternoon', 
                'start_time': '12:00',
                'end_time': '18:00',
            },
            {
                'name': 'night',
                'start_time': '18:00', 
                'end_time': '06:00',
            }
        ]
        
        for session_data in sessions_data:
            session, created = Session.objects.get_or_create(
                name=session_data['name'],
                defaults=session_data
            )
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'Created session: {session.name}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Session already exists: {session.name}')
                )
        
        # Create default day types
        day_types_data = [
            {
                'name': 'weekday',
                'description': 'Monday to Friday',
            },
            {
                'name': 'weekend',
                'description': 'Saturday and Sunday',
            }
        ]
        
        for day_type_data in day_types_data:
            day_type, created = DayType.objects.get_or_create(
                name=day_type_data['name'],
                defaults=day_type_data
            )
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'Created day type: {day_type.name}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Day type already exists: {day_type.name}')
                )
        
        self.stdout.write(
            self.style.SUCCESS('Successfully setup default pricing structure!')
        )

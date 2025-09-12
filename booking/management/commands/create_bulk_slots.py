from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import datetime, date, time, timedelta
from booking.models import Turf, TurfUnit, Slot, Session, DayType


class Command(BaseCommand):
    help = 'Create bulk time slots for a specific date range with enhanced pricing options'

    def add_arguments(self, parser):
        parser.add_argument(
            '--turf-id',
            type=int,
            required=True,
            help='ID of the turf to create slots for'
        )
        parser.add_argument(
            '--unit-ids',
            type=str,
            required=True,
            help='Comma-separated list of unit IDs to create slots for'
        )
        parser.add_argument(
            '--start-date',
            type=str,
            required=True,
            help='Start date in YYYY-MM-DD format'
        )
        parser.add_argument(
            '--end-date',
            type=str,
            required=True,
            help='End date in YYYY-MM-DD format'
        )
        parser.add_argument(
            '--start-time',
            type=str,
            default='06:00',
            help='Start time in HH:MM format (default: 06:00)'
        )
        parser.add_argument(
            '--end-time',
            type=str,
            default='22:00',
            help='End time in HH:MM format (default: 22:00)'
        )
        parser.add_argument(
            '--duration',
            type=int,
            default=60,
            help='Duration in minutes (default: 60)'
        )
        parser.add_argument(
            '--pricing-mode',
            type=str,
            choices=['auto', 'manual', 'template'],
            default='auto',
            help='Pricing mode: auto (pricing matrix), manual (custom prices), template (time-based multipliers)'
        )
        parser.add_argument(
            '--morning-price',
            type=float,
            default=None,
            help='Price for morning slots (6:00-11:59)'
        )
        parser.add_argument(
            '--afternoon-price',
            type=float,
            default=None,
            help='Price for afternoon slots (12:00-16:59)'
        )
        parser.add_argument(
            '--evening-price',
            type=float,
            default=None,
            help='Price for evening slots (17:00-19:59)'
        )
        parser.add_argument(
            '--night-price',
            type=float,
            default=None,
            help='Price for night slots (20:00-5:59)'
        )
        parser.add_argument(
            '--include-weekdays',
            action='store_true',
            default=True,
            help='Include weekdays (Monday-Friday)'
        )
        parser.add_argument(
            '--include-weekends',
            action='store_true',
            default=True,
            help='Include weekends (Saturday-Sunday)'
        )
        parser.add_argument(
            '--skip-existing',
            action='store_true',
            default=True,
            help='Skip slots that already exist'
        )
        parser.add_argument(
            '--force',
            action='store_true',
            default=False,
            help='Force creation even if slots exist'
        )

    def handle(self, *args, **options):
        try:
            # Get turf and units
            turf = Turf.objects.get(id=options['turf_id'])
            unit_ids = [int(x.strip()) for x in options['unit_ids'].split(',')]
            units = TurfUnit.objects.filter(id__in=unit_ids, turf=turf)
            
            if not units.exists():
                self.stdout.write(
                    self.style.ERROR(f'No units found for turf {turf.name} with IDs {unit_ids}')
                )
                return
            
            # Parse dates and times
            start_date = datetime.strptime(options['start_date'], '%Y-%m-%d').date()
            end_date = datetime.strptime(options['end_date'], '%Y-%m-%d').date()
            start_time = datetime.strptime(options['start_time'], '%H:%M').time()
            end_time = datetime.strptime(options['end_time'], '%H:%M').time()
            duration_minutes = options['duration']
            
            # Pricing options
            pricing_mode = options['pricing_mode']
            morning_price = options['morning_price']
            afternoon_price = options['afternoon_price']
            evening_price = options['evening_price']
            night_price = options['night_price']
            
            # Day type options
            include_weekdays = options['include_weekdays']
            include_weekends = options['include_weekends']
            skip_existing = options['skip_existing'] and not options['force']
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'Creating slots for {turf.name} from {start_date} to {end_date}'
                )
            )
            self.stdout.write(f'Units: {", ".join([unit.name for unit in units])}')
            self.stdout.write(f'Time range: {start_time} - {end_time}')
            self.stdout.write(f'Duration: {duration_minutes} minutes')
            self.stdout.write(f'Pricing mode: {pricing_mode}')
            
            # Get or create day types
            weekday_type, _ = DayType.objects.get_or_create(
                name='weekday',
                defaults={'description': 'Monday to Friday pricing'}
            )
            weekend_type, _ = DayType.objects.get_or_create(
                name='weekend',
                defaults={'description': 'Saturday and Sunday pricing'}
            )
            
            slots_created = 0
            slots_skipped = 0
            current_date = start_date
            
            # Generate slots for each date
            while current_date <= end_date:
                # Determine day type and check if we should create slots for this day
                weekday = current_date.weekday()
                if weekday < 5:  # Monday to Friday
                    if not include_weekdays:
                        current_date += timedelta(days=1)
                        continue
                    day_type = weekday_type
                else:  # Saturday and Sunday
                    if not include_weekends:
                        current_date += timedelta(days=1)
                        continue
                    day_type = weekend_type
                
                for unit in units:
                    # Create slots based on time range and duration
                    current_time = start_time
                    
                    while current_time < end_time:
                        # Calculate end time for this slot
                        slot_end_time = datetime.combine(current_date, current_time) + timedelta(minutes=duration_minutes)
                        end_slot_time = slot_end_time.time()
                        
                        # Check if this slot would go beyond the end time
                        if end_slot_time > end_time:
                            break
                        
                        # Check if slot already exists
                        if skip_existing:
                            existing_slot = Slot.objects.filter(
                                turf=turf,
                                unit=unit,
                                date=current_date,
                                start_time=current_time
                            ).first()
                            
                            if existing_slot:
                                slots_skipped += 1
                                current_time = end_slot_time
                                continue
                        
                        # Auto-detect session based on start time
                        session = self.detect_session_for_time(current_time)
                        
                        # Calculate slot price
                        slot_price = self.calculate_slot_price(
                            pricing_mode, current_time, unit, session, day_type,
                            morning_price, afternoon_price, evening_price, night_price
                        )
                        
                        try:
                            # Create the slot
                            Slot.objects.create(
                                turf=turf,
                                unit=unit,
                                date=current_date,
                                start_time=current_time,
                                end_time=end_slot_time,
                                session=session,
                                day_type=day_type,
                                price=slot_price
                            )
                            slots_created += 1
                        except Exception as e:
                            self.stdout.write(
                                self.style.WARNING(f'Error creating slot: {e}')
                            )
                            continue
                        
                        # Move to next slot
                        current_time = end_slot_time
                
                current_date += timedelta(days=1)
            
            # Show results
            self.stdout.write(
                self.style.SUCCESS(
                    f'Successfully created {slots_created} time slots!'
                )
            )
            
            if slots_skipped > 0:
                self.stdout.write(
                    self.style.WARNING(f'Skipped {slots_skipped} existing slots.')
                )
            
            # Show breakdown
            total_days = (end_date - start_date).days + 1
            hours_per_day = len([t for t in range(start_time.hour, end_time.hour + 1)])
            
            self.stdout.write(f'\nBreakdown:')
            self.stdout.write(f'  - Date range: {total_days} days')
            self.stdout.write(f'  - Units: {len(units)}')
            self.stdout.write(f'  - Total slots: {slots_created}')
            self.stdout.write(f'  - Skipped: {slots_skipped}')
            
        except Turf.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f'Turf with ID {options["turf_id"]} not found')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error creating slots: {str(e)}')
            )
    
    def detect_session_for_time(self, time_obj):
        """Detect session based on time"""
        if time(5, 0) <= time_obj < time(12, 0):
            session_name = 'Morning'
        elif time(12, 0) <= time_obj < time(17, 0):
            session_name = 'Afternoon'
        elif time(17, 0) <= time_obj < time(21, 0):
            session_name = 'Evening'
        else:  # 21:00-05:00
            session_name = 'Night'
        
        # Get or create session
        session, _ = Session.objects.get_or_create(
            name=session_name,
            defaults={
                'start_time': time(5, 0) if session_name == 'Morning' else time(0, 0),
                'end_time': time(23, 59) if session_name == 'Night' else time(0, 0),
            }
        )
        return session
    
    def calculate_slot_price(self, pricing_mode, start_time, unit, session, day_type, 
                            morning_price=None, afternoon_price=None, evening_price=None, night_price=None):
        """Calculate slot price based on pricing mode and time"""
        if pricing_mode == 'manual':
            # Use manual pricing based on time
            if time(6, 0) <= start_time < time(12, 0):
                return morning_price or 0
            elif time(12, 0) <= start_time < time(17, 0):
                return afternoon_price or 0
            elif time(17, 0) <= start_time < time(20, 0):
                return evening_price or 0
            else:  # 20:00-5:59
                return night_price or 0
        elif pricing_mode == 'template':
            # Use pricing template from session
            if hasattr(unit, 'base_hourly_rate') and unit.base_hourly_rate:
                # Apply time-based multipliers
                if time(6, 0) <= start_time < time(12, 0):
                    multiplier = 1.0  # Morning - base rate
                elif time(12, 0) <= start_time < time(17, 0):
                    multiplier = 1.2  # Afternoon - 20% premium
                elif time(17, 0) <= start_time < time(20, 0):
                    multiplier = 1.5  # Evening - 50% premium
                else:  # 20:00-5:59
                    multiplier = 1.8  # Night - 80% premium
                
                # Apply day type multiplier
                if day_type.name == 'weekend':
                    multiplier *= 1.3  # Weekend - 30% premium
                
                return unit.base_hourly_rate * multiplier
            else:
                return 0
        else:  # auto mode
            # Use pricing matrix if available, otherwise 0
            try:
                from booking.models import PricingMatrix
                return PricingMatrix.get_effective_price(unit, session, day_type, 0)
            except:
                return 0

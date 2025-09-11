import os 
import django 
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'turfbooking.settings') 
django.setup() 
from django.core.management import call_command 
call_command('auto_expire_bookings') 

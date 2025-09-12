from django.core.management.base import BaseCommand
from django.core.management import call_command
import socket
import subprocess
import sys

class Command(BaseCommand):
    help = 'Run Django server on all network interfaces for mobile access'

    def add_arguments(self, parser):
        parser.add_argument(
            '--port',
            type=int,
            default=8000,
            help='Port to run the server on (default: 8000)'
        )
        parser.add_argument(
            '--host',
            type=str,
            default='0.0.0.0',
            help='Host to bind to (default: 0.0.0.0)'
        )

    def handle(self, *args, **options):
        port = options['port']
        host = options['host']
        
        # Get local IP addresses
        local_ips = self.get_local_ips()
        
        self.stdout.write(
            self.style.SUCCESS(
                f'🚀 Starting Django server for mobile access...\n'
                f'📍 Server will be available at:\n'
                f'   • Local: http://127.0.0.1:{port}\n'
                f'   • Network: http://{host}:{port}\n\n'
                f'📱 Mobile access URLs:\n'
            )
        )
        
        for ip in local_ips:
            self.stdout.write(
                self.style.WARNING(f'   • http://{ip}:{port}')
            )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\n💡 Make sure your phone is on the same WiFi network!\n'
                f'🔒 Press Ctrl+C to stop the server\n'
                f'{"="*60}\n'
            )
        )
        
        # Run the server
        try:
            call_command('runserver', f'{host}:{port}')
        except KeyboardInterrupt:
            self.stdout.write(
                self.style.SUCCESS('\n👋 Server stopped!')
            )

    def get_local_ips(self):
        """Get all local IP addresses"""
        ips = []
        try:
            # Get hostname
            hostname = socket.gethostname()
            
            # Get local IP
            local_ip = socket.gethostbyname(hostname)
            if local_ip.startswith(('192.168.', '10.0.', '172.')):
                ips.append(local_ip)
            
            # Get all network interfaces
            for info in socket.getaddrinfo(hostname, None):
                ip = info[4][0]
                if ip.startswith(('192.168.', '10.0.', '172.')) and ip not in ips:
                    ips.append(ip)
                    
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Could not determine local IP: {e}')
            )
        
        return ips if ips else ['192.168.1.100']  # Fallback

#!/usr/bin/env python3
"""
Script to run Django server with ngrok for mobile access
"""

import subprocess
import time
from pyngrok import ngrok

def main():
    print("🚀 Starting BookNJoy for Mobile Access...")
    
    # Start Django server in background
    print("📱 Starting Django server...")
    django_process = subprocess.Popen([
        'python', 'manage.py', 'runserver', '0.0.0.0:8000'
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    
    # Wait a moment for server to start
    time.sleep(3)
    
    # Create ngrok tunnel
    print("🌐 Creating public tunnel...")
    public_url = ngrok.connect(8000)
    
    print("\n" + "="*60)
    print("🎉 BookNJoy is now accessible on mobile!")
    print("="*60)
    print(f"📱 Mobile URL: {public_url}")
    print(f"💻 Local URL: http://localhost:8000")
    print(f"🏠 Network URL: http://10.235.163.17:8000")
    print("="*60)
    print("\n📋 Instructions:")
    print("1. Open the Mobile URL on your phone browser")
    print("2. Make sure your phone has internet connection")
    print("3. The app will work exactly like on desktop")
    print("\n⏹️  Press Ctrl+C to stop the server")
    print("="*60)
    
    try:
        # Keep the script running
        django_process.wait()
    except KeyboardInterrupt:
        print("\n🛑 Stopping server...")
        django_process.terminate()
        ngrok.disconnect(public_url)
        ngrok.kill()
        print("✅ Server stopped!")

if __name__ == "__main__":
    main()

#!/usr/bin/env python
"""
Vercel Deployment Script for MOSQUITOES
"""
import os
import subprocess
import sys
from pathlib import Path

def deploy_to_vercel():
    """Deploy to Vercel"""
    print("🚀 Starting Vercel deployment...")
    
    # Check if vercel CLI is installed
    try:
        subprocess.run(["vercel", "--version"], check=True, capture_output=True)
        print("✅ Vercel CLI found")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ Vercel CLI not found. Please install it first:")
        print("npm install -g vercel")
        return False
    
    # Check if we're in a git repository
    if not Path(".git").exists():
        print("❌ Not in a git repository. Please initialize git first.")
        return False
    
    print("📦 Preparing for deployment...")
    
    # Create .vercelignore if it doesn't exist
    vercelignore = Path(".vercelignore")
    if not vercelignore.exists():
        vercelignore.write_text("""
# Python
__pycache__/
*.pyc
*.pyo
*.pyd
.Python
env/
venv/
.venv/
pip-log.txt
pip-delete-this-directory.txt

# Django
*.log
local_settings.py
db.sqlite3
db.sqlite3-journal

# Media files (will be served from external storage)
media/

# Development files
.env
.env.local
.env.development.local
.env.test.local
.env.production.local

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# Documentation
*.md
!README.md
""")
        print("✅ Created .vercelignore")
    
    print("🌐 Deploying to Vercel...")
    try:
        # Deploy to Vercel
        result = subprocess.run(["vercel", "--prod"], check=True, capture_output=True, text=True)
        print("✅ Deployment successful!")
        print("🔗 Your app is now live on Vercel!")
        
        # Extract URL from output
        output_lines = result.stdout.split('\n')
        for line in output_lines:
            if 'https://' in line and '.vercel.app' in line:
                print(f"🌐 URL: {line.strip()}")
                break
                
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Deployment failed: {e}")
        print(f"Error output: {e.stderr}")
        return False

def setup_environment():
    """Set up environment for production"""
    print("⚙️ Setting up production environment...")
    
    # Create production requirements.txt if needed
    requirements_file = Path("requirements.txt")
    if requirements_file.exists():
        content = requirements_file.read_text()
        if "psycopg2-binary" not in content:
            content += "\npsycopg2-binary==2.9.10\n"
            requirements_file.write_text(content)
            print("✅ Added psycopg2-binary to requirements.txt")
    
    print("✅ Environment setup complete!")

if __name__ == '__main__':
    print("🎯 MOSQUITOES Vercel Deployment")
    print("=" * 50)
    
    # Setup environment
    setup_environment()
    
    # Deploy
    success = deploy_to_vercel()
    
    if success:
        print("\n🎉 DEPLOYMENT COMPLETED SUCCESSFULLY!")
        print("🌐 Your MOSQUITOES app is now live on Vercel!")
        print("📊 Database: PostgreSQL on Render")
        print("👤 Admin: admin/admin123")
        print("🔧 Configure your domain in Vercel dashboard")
    else:
        print("\n❌ DEPLOYMENT FAILED!")
        print("Please check the error messages above and try again.")

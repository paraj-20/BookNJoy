# TurfBooking Deployment Guide

## 🚀 Production Deployment Options

### For Windows Development
Since Gunicorn doesn't work on Windows, use the Django development server:

```bash
# Option 1: Standard Django server
python manage.py runserver

# Option 2: Custom development script
python run_dev.py

# Option 3: With specific host and port
python manage.py runserver 0.0.0.0:8000
```

### For Linux Production Servers
Use Gunicorn for production deployment:

```bash
# Make the script executable
chmod +x run_production.sh

# Run the production script
./run_production.sh

# Or run Gunicorn directly
gunicorn --config gunicorn.conf.py turfbooking.wsgi:application
```

## 🌐 Deployment Platforms

### 1. Heroku Deployment
```bash
# Install Heroku CLI
# Create Procfile
echo "web: gunicorn turfbooking.wsgi:application" > Procfile

# Deploy
git add .
git commit -m "Deploy to Heroku"
git push heroku main
```

### 2. DigitalOcean App Platform
- Upload your code to GitHub
- Connect to DigitalOcean App Platform
- Use the provided `gunicorn.conf.py` configuration
- Set environment variables in the platform

### 3. AWS EC2/Elastic Beanstalk
- Launch an Ubuntu EC2 instance
- Install Python, pip, and dependencies
- Use the production script: `./run_production.sh`

### 4. Vercel (for Django)
```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
vercel --prod
```

## ⚙️ Environment Configuration

### Required Environment Variables
Create a `.env` file with:

```env
# Django Settings
SECRET_KEY=your-secret-key-here
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com

# Database
DATABASE_URL=postgresql://user:password@host:port/database

# Email Settings
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password

# Payment Gateways
STRIPE_PUBLISHABLE_KEY=pk_live_...
STRIPE_SECRET_KEY=sk_live_...
RAZORPAY_KEY_ID=rzp_live_...
RAZORPAY_KEY_SECRET=your-razorpay-secret

# Static Files
STATIC_URL=/static/
STATIC_ROOT=/path/to/static/files
MEDIA_URL=/media/
MEDIA_ROOT=/path/to/media/files
```

## 🔧 Production Checklist

### Before Deployment
- [ ] Set `DEBUG = False` in settings
- [ ] Configure `ALLOWED_HOSTS`
- [ ] Set up production database
- [ ] Configure static file serving
- [ ] Set up SSL certificate
- [ ] Configure email settings
- [ ] Test payment integrations
- [ ] Set up monitoring and logging

### Security Considerations
- [ ] Use environment variables for secrets
- [ ] Enable HTTPS
- [ ] Configure CORS properly
- [ ] Set up rate limiting
- [ ] Regular security updates
- [ ] Database backups

## 📊 Monitoring & Maintenance

### Logging
```python
# In settings.py
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': 'django.log',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['file'],
            'level': 'INFO',
            'propagate': True,
        },
    },
}
```

### Health Checks
```python
# Create health check endpoint
def health_check(request):
    return JsonResponse({'status': 'healthy'})
```

## 🚨 Troubleshooting

### Common Issues
1. **Static files not loading**: Run `python manage.py collectstatic`
2. **Database connection errors**: Check database credentials
3. **Permission errors**: Check file permissions on server
4. **Memory issues**: Adjust Gunicorn worker count

### Performance Optimization
- Use CDN for static files
- Enable database query caching
- Use Redis for session storage
- Optimize database queries
- Enable Gzip compression

## 📞 Support
For deployment issues, check:
- Django documentation
- Gunicorn documentation
- Platform-specific guides
- Server logs for error details
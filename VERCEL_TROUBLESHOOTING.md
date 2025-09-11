# 🔧 Vercel Deployment Troubleshooting Guide

## Current Issue: FUNCTION_INVOCATION_FAILED

### Step 1: Check Environment Variables

Make sure these are set in Vercel dashboard (Settings → Environment Variables):

```
SECRET_KEY=your-super-secret-key-here
DEBUG=False
ALLOWED_HOSTS=*.vercel.app,localhost,127.0.0.1
DATABASE_URL=postgresql://user:pass@host:port/database
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
DEFAULT_FROM_EMAIL=your-email@gmail.com
STRIPE_SECRET_KEY=sk_test_your_key
STRIPE_PUBLISHABLE_KEY=pk_test_your_key
STRIPE_WEBHOOK_SECRET=whsec_your_secret
PAYMENT_TEST_MODE=True
PAYMENT_HOLD_MINUTES=7
```

### Step 2: Database Connection Test

Test your database connection by visiting:
`https://your-app.vercel.app/api/test`

This should show: "Vercel function is working!"

### Step 3: Check Vercel Function Logs

1. Go to Vercel Dashboard
2. Click on your project
3. Go to "Functions" tab
4. Click on the function that's failing
5. Check the logs for specific error messages

### Step 4: Common Issues & Solutions

#### Issue 1: Database Connection Error
**Error:** `django.db.utils.OperationalError`
**Solution:** 
- Check DATABASE_URL format
- Ensure database is running on Render
- Verify credentials

#### Issue 2: Import Error
**Error:** `ModuleNotFoundError`
**Solution:**
- Check PYTHONPATH is set
- Verify all dependencies are installed

#### Issue 3: Settings Error
**Error:** `django.core.exceptions.ImproperlyConfigured`
**Solution:**
- Check SECRET_KEY is set
- Verify DEBUG setting
- Check ALLOWED_HOSTS

### Step 5: Manual Database Setup

If database isn't connecting, run these commands in Vercel function terminal:

```bash
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser
```

### Step 6: Test Individual Components

1. **Test basic function:** Visit `/api/test`
2. **Test database:** Check if migrations run
3. **Test static files:** Check if CSS/JS load
4. **Test admin:** Visit `/admin/`

## Quick Fix Commands

### Reset Environment Variables
1. Go to Vercel → Settings → Environment Variables
2. Delete all variables
3. Re-add them one by one
4. Redeploy

### Force Redeploy
1. Go to Vercel → Deployments
2. Click "Redeploy" on latest deployment
3. Wait for completion

### Check Function Status
Visit these URLs to test:
- `https://your-app.vercel.app/api/test` - Basic function test
- `https://your-app.vercel.app/admin/` - Django admin
- `https://your-app.vercel.app/` - Main website

## Still Having Issues?

1. **Check Vercel logs** for specific error messages
2. **Verify database** is running on Render
3. **Test locally** with same environment variables
4. **Contact support** with specific error messages

## Success Indicators

✅ Function loads without 500 error
✅ Database migrations run successfully  
✅ Admin panel accessible
✅ Static files load correctly
✅ User registration works

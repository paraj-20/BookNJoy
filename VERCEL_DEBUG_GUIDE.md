# 🔧 Vercel Debug Guide - Step by Step Fix

## Current Issue: FUNCTION_INVOCATION_FAILED

### Step 1: Test Basic Function First

Before fixing Django, let's test if Vercel functions work at all:

1. **Deploy the current code**
2. **Visit:** `https://your-app.vercel.app/api/test`
3. **Should show:** "Vercel Function Test" page

If this works, Vercel is fine. If not, there's a Vercel configuration issue.

### Step 2: Check Environment Variables

In Vercel Dashboard → Settings → Environment Variables, make sure you have:

```
SECRET_KEY=your-super-secret-key-here-make-it-very-long-and-random
DEBUG=False
ALLOWED_HOSTS=*.vercel.app,localhost,127.0.0.1
DATABASE_URL=postgresql://user:pass@host:port/database
```

### Step 3: Check Function Logs

1. Go to Vercel Dashboard
2. Click your project
3. Go to "Functions" tab
4. Click on the function that's failing
5. Click "Logs" tab
6. Look for specific error messages

### Step 4: Common Error Messages & Fixes

#### Error: "No module named 'django'"
**Fix:** Add Django to requirements.txt (already done)

#### Error: "Database connection failed"
**Fix:** Check DATABASE_URL format and credentials

#### Error: "SECRET_KEY not set"
**Fix:** Add SECRET_KEY to environment variables

#### Error: "ALLOWED_HOSTS not configured"
**Fix:** Add ALLOWED_HOSTS to environment variables

### Step 5: Minimal Test Configuration

If nothing works, try this minimal setup:

1. **Create a simple test function:**
   ```python
   # api/simple.py
   def handler(request):
       return {'statusCode': 200, 'body': 'Hello World'}
   ```

2. **Update vercel.json:**
   ```json
   {
     "version": 2,
     "builds": [{"src": "api/simple.py", "use": "@vercel/python"}],
     "routes": [{"src": "/(.*)", "dest": "/api/simple.py"}]
   }
   ```

3. **Test:** Visit your Vercel URL

### Step 6: Gradual Django Setup

Once basic functions work:

1. **Add Django step by step**
2. **Test each step**
3. **Check logs for errors**

### Step 7: Database Connection Test

Create a simple database test:

```python
# api/db_test.py
import os
import psycopg2

def handler(request):
    try:
        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        return {'statusCode': 200, 'body': 'Database connected!'}
    except Exception as e:
        return {'statusCode': 500, 'body': f'Database error: {str(e)}'}
```

### Step 8: Full Django Setup

Only after basic tests work:

1. **Use the main wsgi.py**
2. **Add all environment variables**
3. **Test step by step**

## Quick Fix Checklist

- [ ] Test basic function (`/api/test`)
- [ ] Check environment variables
- [ ] Check function logs
- [ ] Test database connection
- [ ] Test Django step by step

## Still Not Working?

1. **Share the exact error from function logs**
2. **Check if DATABASE_URL is correct**
3. **Verify all environment variables are set**
4. **Try the minimal test configuration first**

The key is to test each component separately before combining them!

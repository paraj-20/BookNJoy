# Render Database Setup Guide

## Step 1: Create PostgreSQL Database on Render

1. Go to [Render.com](https://render.com) and sign up/login
2. Click "New" → "PostgreSQL"
3. Configure your database:
   - **Name**: `book-website-db`
   - **Database**: `book_website`
   - **User**: `book_website_user`
   - **Password**: Generate a strong password (save this!)
   - **Region**: Choose closest to your users (e.g., Oregon for US West)
   - **Plan**: Start with Free tier for testing

4. Click "Create Database"
5. Wait for the database to be provisioned (2-3 minutes)

## Step 2: Get Database Connection Details

Once your database is ready:

1. Go to your database dashboard
2. Click on "Connect" tab
3. Copy the **External Database URL** - it looks like:
   ```
   postgresql://book_website_user:password@dpg-xxxxx-a.oregon-postgres.render.com/book_website
   ```

## Step 3: Configure Vercel Environment Variables

1. Go to your Vercel project dashboard
2. Go to Settings → Environment Variables
3. Add the following variables:

### Required Variables:
```
SECRET_KEY=your-super-secret-key-here-make-it-long-and-random
DEBUG=False
ALLOWED_HOSTS=*.vercel.app,localhost,127.0.0.1
DATABASE_URL=postgresql://book_website_user:password@dpg-xxxxx-a.oregon-postgres.render.com/book_website
```

### Email Configuration:
```
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
DEFAULT_FROM_EMAIL=your-email@gmail.com
```

### Stripe Configuration:
```
STRIPE_SECRET_KEY=sk_test_your_stripe_secret_key
STRIPE_PUBLISHABLE_KEY=pk_test_your_stripe_publishable_key
STRIPE_WEBHOOK_SECRET=whsec_your_webhook_secret
```

### Optional Variables:
```
PAYMENT_TEST_MODE=True
PAYMENT_HOLD_MINUTES=7
GOOGLE_MAPS_API_KEY=your-google-maps-api-key
```

## Step 4: Deploy and Initialize Database

1. After setting environment variables, redeploy your Vercel project
2. Once deployed, you need to run database migrations
3. You can do this by:
   - Using Vercel's function logs to run commands
   - Or by creating a temporary management command

## Step 5: Test Database Connection

Visit your Vercel URL and check if:
- The website loads without database errors
- You can access the admin panel at `/admin/`
- User registration works
- Turf booking functionality works

## Troubleshooting

### Common Issues:

1. **Database Connection Error**:
   - Check DATABASE_URL format
   - Ensure database is running on Render
   - Verify credentials

2. **Migration Errors**:
   - Check Django logs in Vercel
   - Ensure all environment variables are set
   - Try running migrations manually

3. **Static Files Not Loading**:
   - Check if collectstatic was run
   - Verify WhiteNoise configuration

### Database Management:

- **Reset Database**: Delete and recreate on Render
- **Backup**: Use Render's backup feature
- **Monitor**: Check Render's database metrics

## Security Notes

- Change default admin password after setup
- Use strong SECRET_KEY
- Enable SSL in production
- Regularly backup your database
- Monitor database usage and upgrade plan if needed

## Next Steps

After database setup:
1. Test all functionality
2. Set up email notifications
3. Configure Stripe payments
4. Add your domain name
5. Set up monitoring and alerts

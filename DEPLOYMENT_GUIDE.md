# Cricket Booking Website - Deployment Guide

This guide will help you deploy the Django-based cricket booking website on Vercel with a PostgreSQL database.

## Prerequisites

1. GitHub account
2. Vercel account
3. Render account (for database)
4. Stripe account (for payments)

## Step 1: Database Setup (Render)

1. Go to [Render.com](https://render.com) and sign up/login
2. Create a new PostgreSQL database:
   - Click "New" → "PostgreSQL"
   - Name: `book-website-db`
   - Database: `book_website`
   - User: `book_website_user`
   - Password: Generate a strong password
   - Region: Choose closest to your users
3. Note down the connection details:
   - Host
   - Port
   - Database name
   - Username
   - Password

## Step 2: Environment Variables

Create a `.env` file in your project root with the following variables:

```env
# Django Settings
SECRET_KEY=your-super-secret-key-here
DEBUG=False
ALLOWED_HOSTS=localhost,127.0.0.1,*.vercel.app

# Database Configuration
DATABASE_URL=postgresql://username:password@host:port/database_name

# Email Configuration
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
DEFAULT_FROM_EMAIL=your-email@gmail.com

# Stripe Configuration
STRIPE_SECRET_KEY=sk_test_your_secret_key_here
STRIPE_PUBLISHABLE_KEY=pk_test_your_publishable_key_here
STRIPE_WEBHOOK_SECRET=whsec_your_webhook_secret_here

# Payment Settings
PAYMENT_TEST_MODE=True
PAYMENT_HOLD_MINUTES=7

# Google Maps API (optional)
GOOGLE_MAPS_API_KEY=your-google-maps-api-key
```

## Step 3: Vercel Deployment

1. Push your code to GitHub repository: `https://github.com/Sujal525/book_website`

2. Go to [Vercel.com](https://vercel.com) and sign up/login

3. Import your GitHub repository:
   - Click "New Project"
   - Import from GitHub: `Sujal525/book_website`
   - Framework Preset: Other
   - Root Directory: `/` (root)

4. Configure environment variables in Vercel:
   - Go to Project Settings → Environment Variables
   - Add all the variables from your `.env` file

5. Deploy:
   - Click "Deploy"
   - Wait for deployment to complete

## Step 4: Database Migration

After deployment, you need to run database migrations:

1. Go to your Vercel project dashboard
2. Go to Functions tab
3. Find your `wsgi.py` function
4. In the terminal, run:
   ```bash
   python manage.py migrate
   python manage.py collectstatic --noinput
   ```

## Step 5: Create Superuser

Create an admin user for the Django admin panel:

1. In the Vercel function terminal:
   ```bash
   python manage.py createsuperuser
   ```

## Step 6: Test the Deployment

1. Visit your Vercel URL
2. Test the main functionality:
   - User registration/login
   - Turf booking
   - Payment integration
   - Admin panel access

## Troubleshooting

### Common Issues:

1. **Static files not loading**: Ensure `collectstatic` is run and WhiteNoise is configured
2. **Database connection errors**: Check DATABASE_URL format and credentials
3. **CSRF errors**: Verify CSRF_TRUSTED_ORIGINS includes your Vercel domain
4. **Email not sending**: Check email credentials and SMTP settings

### Debug Mode:

To enable debug mode temporarily:
1. Go to Vercel Environment Variables
2. Set `DEBUG=True`
3. Redeploy

## Production Checklist

- [ ] Database migrations completed
- [ ] Static files collected
- [ ] Environment variables set
- [ ] SSL certificate active
- [ ] Email functionality tested
- [ ] Payment integration tested
- [ ] Admin user created
- [ ] Error monitoring set up

## Support

For issues or questions:
1. Check the Django logs in Vercel dashboard
2. Review the deployment logs
3. Test locally with production settings

## Additional Features

The website includes:
- User authentication and authorization
- Turf booking system
- Payment integration with Stripe
- Email notifications
- Admin dashboard
- Tournament management
- Location services
- Promotional codes
- Mobile-responsive design

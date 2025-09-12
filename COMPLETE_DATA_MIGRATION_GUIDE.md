# 🚀 Complete Data Migration Guide

## Your SQLite Database → Render PostgreSQL

This guide will help you transfer ALL data from your local `db.sqlite3` to your Render PostgreSQL database.

## Step 1: Export Data from SQLite (Run Locally)

1. **Make sure you're in your project directory**
2. **Run the export script:**
   ```bash
   python export_sqlite_data.py
   ```
3. **This creates `exported_data.json`** with all your data

## Step 2: Upload Data to Production

1. **Copy the `exported_data.json` file** to your project
2. **Commit and push to GitHub:**
   ```bash
   git add exported_data.json
   git commit -m "Add exported SQLite data"
   git push
   ```

## Step 3: Import Data to PostgreSQL

The data will be automatically imported when you deploy to Vercel, or you can run:

```bash
python import_data_to_postgres.py
```

## What Gets Migrated:

### ✅ **Users**
- All user accounts
- Admin users
- User profiles and settings

### ✅ **Turfs**
- All cricket grounds
- Descriptions, locations, prices
- Facilities and capacity

### ✅ **Turf Units**
- All ground units
- Pricing and availability
- Descriptions

### ✅ **Bookings**
- All booking history
- User bookings
- Time slots and pricing

### ✅ **Tournaments**
- All tournaments
- Entry fees and dates
- Organizer information

### ✅ **Promo Codes**
- All promotional codes
- Discount values and types
- Usage limits

### ✅ **Media Files**
- All images
- Turf photos
- Tournament images
- User uploads

## Step 4: Verify Migration

After deployment, check:

1. **Admin Panel:** `https://your-app.vercel.app/admin/`
2. **User Login:** Use your existing credentials
3. **Data Display:** Check if all turfs, bookings, etc. are visible
4. **Images:** Verify all images load correctly

## Quick Commands:

```bash
# Export data from SQLite
python export_sqlite_data.py

# Import data to PostgreSQL
python import_data_to_postgres.py

# Copy media files
python copy_media_files.py

# Complete migration
python migrate_sqlite_to_postgres.py
```

## Troubleshooting:

### If data doesn't appear:
1. Check Vercel function logs
2. Verify database connection
3. Run import script manually

### If images don't load:
1. Check static files collection
2. Verify media file paths
3. Check file permissions

## Expected Result:

Your website will have:
- ✅ All your existing users
- ✅ All turfs and bookings
- ✅ All tournaments and promo codes
- ✅ All images and media files
- ✅ Complete booking history
- ✅ Admin panel with all data

**Your website will be exactly like your local version but running on Vercel + Render!** 🎉

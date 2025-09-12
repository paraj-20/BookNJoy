# Advertisement/Promotion Module

This module allows administrators to create and manage promotional advertisements that appear as popups on the landing page.

## Features

- **Admin Management**: Upload images, set promo codes, control active status
- **Universal Display**: Shows to both logged-in and non-logged-in users
- **Auto-timer**: Popup automatically disappears after 10 seconds
- **Responsive Design**: Works on all device sizes
- **Smart Activation**: Only one advertisement can be active at a time

## How It Works

### 1. Admin Setup
1. Go to Django Admin → Advertisements
2. Click "Add Advertisement"
3. Fill in the details:
   - **Title**: Name of the promotion
   - **Image**: Square image (recommended: 400x400px)
   - **Promo Code**: Optional promotional code
   - **Description**: Details about the offer
   - **Is Active**: Check this to make it visible
   - **End Date**: Optional expiration date

### 2. User Experience
- Advertisement appears 2 seconds after landing page loads
- Shows for exactly 10 seconds then auto-closes
- Users can manually close with X button, Escape key, or clicking outside
- Only active advertisements are displayed

## Technical Details

### Models
- `Advertisement`: Stores promotion data with image, promo code, and status

### Views
- `get_active_advertisement`: API endpoint to fetch current active advertisement

### Templates
- Added to `landing.html` with popup HTML and JavaScript

### URLs
- `/advertisement/`: API endpoint for fetching advertisement data

## Admin Features

- **List View**: Shows all advertisements with status indicators
- **Filters**: Filter by active status, dates
- **Search**: Search by title, description, or promo code
- **Auto-deactivation**: When activating a new advertisement, others are automatically deactivated
- **Image Management**: Automatic upload to `advertisements/` folder

## Customization

### Change Display Duration
Edit the JavaScript in `landing.html`:
```javascript
let countdown = 10; // Change this number
```

### Change Popup Delay
Edit the setTimeout in `landing.html`:
```javascript
setTimeout(() => {
    // ... fetch advertisement
}, 2000); // Change 2000ms to desired delay
```

### Modify Popup Style
Edit the CSS classes in the popup HTML structure in `landing.html`.

## File Structure

```
booking/
├── models.py          # Advertisement model
├── admin.py          # Admin interface
├── views.py          # API view
├── urls.py           # URL routing
└── templates/
    └── booking/
        └── landing.html  # Popup HTML + JavaScript
```

## Usage Example

1. **Create Advertisement**:
   - Title: "Summer Sale - 20% Off!"
   - Image: summer_sale.jpg
   - Promo Code: SUMMER20
   - Description: "Get 20% off on all turf bookings this summer!"
   - Is Active: ✓

2. **Result**: Users see a popup with the summer sale image, promo code, and countdown timer

## Notes

- Only one advertisement can be active at a time
- Images are automatically resized and optimized
- Popup is responsive and works on mobile devices
- Advertisement data is cached for performance
- No user authentication required to view advertisements

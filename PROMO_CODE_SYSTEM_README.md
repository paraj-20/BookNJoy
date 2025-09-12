# Promo Code System - Complete Implementation

## Overview
A comprehensive promo code system for the TurfBook application with admin dashboard, payment integration, and mobile responsiveness.

## Features

### 🎯 Core Features
- **Promo Code Management**: Create, edit, and manage promotional codes
- **Multiple Discount Types**: Percentage, fixed amount, free slots, BOGO
- **Usage Tracking**: Track usage statistics and analytics
- **Admin Dashboard**: Beautiful, responsive admin interface
- **Payment Integration**: Seamless integration with payment page
- **Mobile Responsive**: Works perfectly on all devices
- **Comprehensive Testing**: Full test suite included

### 🏷️ Promo Code Types
1. **Percentage Discount**: e.g., 20% off (with optional max discount cap)
2. **Fixed Amount**: e.g., ₹100 off
3. **Free Slot**: Free slot promotions
4. **Buy One Get One**: BOGO offers

### 📊 Admin Features
- **Dashboard**: Overview with statistics and charts
- **Code Management**: Create, edit, delete promo codes
- **Category Management**: Organize codes by categories
- **Usage Analytics**: Track performance and usage patterns
- **Bulk Operations**: Manage multiple codes at once

## Installation & Setup

### 1. Database Migration
```bash
python manage.py makemigrations promotions
python manage.py migrate
```

### 2. Create Sample Data
```bash
python manage.py create_sample_promo_codes
```

### 3. Run Tests
```bash
python manage.py test promotions
```

## Usage

### Admin Interface
1. Go to Django Admin: `/admin/`
2. Navigate to "Promotions" section
3. Create categories and promo codes
4. Monitor usage and analytics

### Payment Page Integration
1. Users can enter promo codes on the payment page
2. Available codes are displayed automatically
3. Real-time validation and discount calculation
4. Receipt shows discount details

### API Endpoints

#### Validate Promo Code
```http
POST /promotions/api/validate-promo-code/
Content-Type: application/json

{
    "promo_code": "WELCOME20",
    "booking_amount": 200.0,
    "turf_id": 1
}
```

#### Get Available Promo Codes
```http
GET /promotions/api/available-promo-codes/?turf_id=1
```

#### Apply Promo Code
```http
POST /promotions/api/apply-promo-code/
Content-Type: application/json

{
    "promo_code": "WELCOME20",
    "booking_id": 123,
    "booking_amount": 200.0
}
```

## Models

### PromotionCategory
- `name`: Category name
- `description`: Category description
- `color`: Hex color code for UI
- `icon`: Emoji or icon identifier
- `is_active`: Active status

### PromoCode
- `code`: Unique promo code
- `title`: Display title
- `description`: Code description
- `category`: Associated category
- `discount_type`: Type of discount
- `discount_value`: Discount amount/percentage
- `max_discount`: Maximum discount cap
- `max_uses`: Total usage limit
- `max_uses_per_user`: Per-user usage limit
- `min_booking_amount`: Minimum booking amount
- `start_date`/`end_date`: Validity period
- `applicable_turfs`: Turf restrictions
- `applicable_sport_categories`: Sport restrictions

### PromoCodeUsage
- `promo_code`: Associated promo code
- `user`: User who used the code
- `booking`: Associated booking
- `discount_amount`: Discount applied
- `original_amount`: Original booking amount
- `final_amount`: Final amount after discount

## Services

### PromoCodeService
Main service class for promo code operations:

```python
from promotions.services import PromoCodeService

service = PromoCodeService()

# Validate a promo code
result = service.validate_promo_code('WELCOME20', user, 200.0, turf_id)

# Apply a promo code
result = service.apply_promo_code('WELCOME20', user, booking, 200.0)

# Get available codes for user
codes = service.get_user_promo_codes(user, turf_id)

# Get promo code statistics
stats = service.get_promo_code_stats(promo_code)
```

## Sample Promo Codes

The system comes with pre-configured sample codes:

1. **WELCOME20**: 20% off for new users (max ₹500)
2. **SAVE100**: ₹100 off on bookings above ₹500
3. **LOYALTY15**: 15% off for loyal customers (max ₹300)
4. **FLASH50**: 50% off flash sale (max ₹1000)
5. **FIRSTBOOK**: ₹200 off first booking
6. **WEEKEND25**: 25% off weekend bookings (max ₹400)

## Testing

### Running Tests
```bash
# Run all tests
python manage.py test promotions

# Run specific test class
python manage.py test promotions.tests.PromoCodeModelTest

# Run with coverage
coverage run --source='.' manage.py test promotions
coverage report
```

### Test Coverage
- Model validation and business logic
- Service layer functionality
- API endpoint testing
- Integration testing
- Edge cases and error handling

## Mobile Responsiveness

The system is fully responsive with:
- Mobile-first design approach
- Touch-friendly interfaces
- Optimized layouts for all screen sizes
- Smooth animations and transitions

## Security Features

- CSRF protection on all forms
- Input validation and sanitization
- Rate limiting on API endpoints
- User authentication required
- Admin permission checks

## Performance Optimizations

- Database query optimization
- Caching for frequently accessed data
- Lazy loading for large datasets
- Efficient pagination
- Background task processing

## Customization

### Adding New Discount Types
1. Add new choice to `DISCOUNT_TYPE_CHOICES`
2. Update `calculate_discount` method
3. Add validation logic
4. Update admin interface

### Custom Validation Rules
Override the `validate_promo_code` method in `PromoCodeService` to add custom validation logic.

### UI Customization
All templates use Tailwind CSS and can be easily customized by modifying the template files.

## Troubleshooting

### Common Issues

1. **Promo code not applying**
   - Check if code is active and not expired
   - Verify minimum booking amount requirement
   - Check usage limits

2. **API errors**
   - Ensure CSRF token is included
   - Check user authentication
   - Verify request format

3. **Admin interface issues**
   - Check user permissions
   - Verify app is in INSTALLED_APPS
   - Run migrations

### Debug Mode
Enable debug mode in settings to see detailed error messages:
```python
DEBUG = True
```

## Future Enhancements

- [ ] Bulk promo code generation
- [ ] Advanced analytics dashboard
- [ ] Email notifications for promo codes
- [ ] Integration with external marketing tools
- [ ] A/B testing for promo codes
- [ ] Geographic restrictions
- [ ] Time-based restrictions (specific hours)

## Support

For issues or questions:
1. Check the test cases for usage examples
2. Review the admin interface documentation
3. Check Django logs for error details
4. Refer to the API documentation above

## License

This promo code system is part of the TurfBook application and follows the same licensing terms.

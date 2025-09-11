# Promotions & Referral Program App

A comprehensive Django application for managing promotional codes, referral programs, and user wallets in the BookNJoy turf booking system.

## 🚀 Features

### 🎯 Promotional Codes
- **Multiple Discount Types**: Percentage, fixed amount, free slots, buy-one-get-one
- **Flexible Targeting**: Apply to specific turfs, sports, or categories
- **Usage Limits**: Set maximum uses per code and per user
- **Validity Periods**: Start and end dates with automatic expiration
- **Real-time Validation**: AJAX-powered promo code validation
- **Usage Tracking**: Monitor total uses and discount amounts given

### 👥 Referral System
- **Automatic Code Generation**: Unique referral codes for each user
- **Dual Rewards**: Both referrer and referee get benefits
- **Flexible Reward Types**: Percentage or fixed amount rewards
- **Program Management**: Multiple referral programs with different configurations
- **Referral Tracking**: Monitor referral status and completion
- **Multi-channel Sharing**: WhatsApp, Email, SMS, Social Media, QR Codes

### 💰 User Wallet System
- **Digital Wallet**: Store and manage user credits
- **Transaction History**: Track all wallet activities
- **Multiple Sources**: Top-ups, referral rewards, promotional credits
- **Secure Operations**: Atomic transactions with balance validation
- **Quick Actions**: Fast top-up with preset amounts

### 🎁 Special Offers
- **Campaign Management**: Seasonal, holiday, and custom offers
- **Targeted Promotions**: First-time user, loyalty, and seasonal campaigns
- **Usage Analytics**: Track offer performance and user engagement

## 🏗️ Architecture

### Models
- **PromotionCategory**: Organize promotions by type
- **PromoCode**: Core promotional code functionality
- **PromoCodeUsage**: Track code usage and discounts
- **ReferralProgram**: Configure referral reward structures
- **ReferralCode**: Individual user referral codes
- **Referral**: Track referral relationships and status
- **Reward**: Manage user rewards and expiry
- **SpecialOffer**: Campaign-based promotional offers
- **UserWallet**: User wallet and balance management
- **WalletTransaction**: Detailed transaction history

### Services
- **PromotionService**: Handle promo code validation and application
- **WalletService**: Manage wallet operations and transactions
- **ReferralService**: Process referrals and reward distribution

### Views
- **Promo Code Management**: Validation, application, and details
- **Referral System**: Code sharing, tracking, and management
- **Wallet Operations**: Balance, transactions, and top-ups
- **Promotional Offers**: Display and management of active offers

## 🛠️ Installation & Setup

### 1. Add to INSTALLED_APPS
```python
INSTALLED_APPS = [
    # ... other apps
    'promotions',
]
```

### 2. Include URLs
```python
urlpatterns = [
    # ... other URLs
    path('promotions/', include('promotions.urls', namespace='promotions')),
]
```

### 3. Run Migrations
```bash
python manage.py makemigrations promotions
python manage.py migrate
```

### 4. Create Superuser
```bash
python manage.py createsuperuser
```

## 📱 Admin Interface

### Promotional Codes
- Create and manage promo codes with detailed configurations
- Set discount types, values, and usage limits
- Target specific turfs and sport categories
- Monitor usage statistics and performance

### Referral Programs
- Configure reward structures for referrers and referees
- Set minimum booking amounts and valid sports
- Track total referrals and rewards given
- Manage program validity periods

### User Management
- Monitor user wallets and balances
- Track referral activities and rewards
- View transaction histories
- Manage promotional code usage

## 🔧 Configuration

### Environment Variables
```bash
# Optional: Customize default settings
PROMOTION_DEFAULT_CURRENCY=INR
REFERRAL_REWARD_EXPIRY_DAYS=90
WALLET_MIN_TOPUP_AMOUNT=1.00
```

### Customization
- Modify reward calculation logic in `PromotionService`
- Customize referral code generation in `ReferralCode` model
- Adjust wallet transaction types and sources
- Configure promotional offer types and categories

## 📊 Usage Examples

### Apply Promo Code
```python
from promotions.services import PromotionService

# Validate promo code
result = PromotionService.validate_promo_code(
    code="SAVE20", 
    user=user, 
    booking_amount=1000.00,
    turf_id=1
)

if result['valid']:
    # Apply to booking
    success = PromotionService.apply_promo_code_to_booking(
        "SAVE20", booking, user
    )
```

### Process Referral
```python
# Handle new user signup with referral
result = PromotionService.process_referral_signup(
    referral_code="REF123", 
    new_user=new_user
)

# Complete referral on first booking
if booking.user.bookings.count() == 1:
    PromotionService.complete_referral_on_first_booking(booking)
```

### Wallet Operations
```python
from promotions.services import WalletService

# Add credit to wallet
wallet = WalletService.add_credit_to_wallet(user, 100.00, 'top_up')

# Deduct credit for booking
success = WalletService.deduct_credit_from_wallet(user, 50.00, 'booking')
```

## 🎨 Frontend Integration

### Promo Code Input
```html
<div class="promo-code-section">
    <input type="text" id="promoCode" placeholder="Enter promo code">
    <button onclick="validatePromoCode()">Apply</button>
</div>

<script>
function validatePromoCode() {
    const code = document.getElementById('promoCode').value;
    fetch('/promotions/promo-code/validate/', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
            promo_code: code,
            booking_amount: 1000.00
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.valid) {
            showDiscount(data.discount_amount);
        } else {
            showError(data.error);
        }
    });
}
</script>
```

### Referral Code Display
```html
<div class="referral-code">
    <h3>Your Referral Code: {{ referral_code.code }}</h3>
    <button onclick="copyReferralCode('{{ referral_code.code }}')">
        Copy Code
    </button>
    <div class="share-buttons">
        <button onclick="shareViaWhatsApp()">Share on WhatsApp</button>
        <button onclick="shareViaEmail()">Share via Email</button>
    </div>
</div>
```

## 🔒 Security Features

- **CSRF Protection**: All forms include CSRF tokens
- **User Authentication**: Login required for sensitive operations
- **Input Validation**: Comprehensive form and data validation
- **SQL Injection Protection**: Django ORM prevents SQL injection
- **XSS Protection**: Template auto-escaping and safe HTML rendering

## 📈 Performance Optimization

- **Database Indexing**: Optimized queries with proper indexes
- **Caching**: Template and query result caching
- **Lazy Loading**: Load related objects only when needed
- **Pagination**: Limit large result sets
- **Background Tasks**: Async processing for heavy operations

## 🧪 Testing

### Run Tests
```bash
python manage.py test promotions
```

### Test Coverage
- Model validation and methods
- Service layer functionality
- View logic and form handling
- Admin interface operations
- URL routing and permissions

## 🚀 Deployment

### Production Settings
```python
# Disable debug mode
DEBUG = False

# Configure static files
STATIC_ROOT = '/path/to/static/'
MEDIA_ROOT = '/path/to/media/'

# Database configuration
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'your_db_name',
        'USER': 'your_db_user',
        'PASSWORD': 'your_db_password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

### Static Files
```bash
python manage.py collectstatic
```

## 📚 API Documentation

### Endpoints

#### Promo Code Validation
- **URL**: `/promotions/promo-code/validate/`
- **Method**: POST
- **Data**: `{"promo_code": "CODE", "booking_amount": 1000.00}`
- **Response**: `{"valid": true, "discount_amount": 200.00, "final_amount": 800.00}`

#### Apply Promo Code
- **URL**: `/promotions/promo-code/apply/<booking_id>/`
- **Method**: POST
- **Data**: `{"promo_code": "CODE"}`
- **Response**: Success/error message

#### Wallet Operations
- **URL**: `/promotions/wallet/`
- **Method**: GET
- **Response**: Wallet balance and transaction history

#### Referral Management
- **URL**: `/promotions/referrals/`
- **Method**: GET
- **Response**: Referral codes and statistics

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:
- Create an issue in the repository
- Contact the development team
- Check the documentation and examples

## 🔄 Changelog

### Version 1.0.0
- Initial release with core promotional functionality
- Referral system with dual rewards
- User wallet system
- Comprehensive admin interface
- Mobile-responsive templates
- Multi-channel referral sharing

---

**Built with ❤️ for BookNJoy**

# Integration Guide: Adding Promotions to Existing Booking System

This guide explains how to integrate the promotions app with your existing BookNJoy booking system.

## 🔗 Quick Integration Steps

### 1. Add Promo Code Input to Booking Forms

Add this HTML to your booking form:

```html
<!-- Add this before the payment section -->
<div class="form-group">
    <label for="promoCode">Promo Code (Optional)</label>
    <div class="input-group">
        <input type="text" class="form-control" id="promoCode" placeholder="Enter promo code">
        <div class="input-group-append">
            <button type="button" class="btn btn-outline-primary" onclick="validatePromoCode()">
                Apply
            </button>
        </div>
    </div>
    <div id="promoCodeMessage" class="mt-2"></div>
</div>

<!-- Add this to show discount -->
<div id="discountDisplay" class="alert alert-success" style="display: none;">
    <strong>Promo Code Applied!</strong>
    <span id="discountAmount"></span> off your booking
</div>
```

### 2. Add JavaScript for Promo Code Validation

```javascript
let currentPromoCode = null;
let currentDiscount = 0;

function validatePromoCode() {
    const promoCode = document.getElementById('promoCode').value;
    const bookingAmount = parseFloat(document.getElementById('totalAmount').textContent.replace('₹', ''));
    
    if (!promoCode) {
        showPromoMessage('Please enter a promo code', 'danger');
        return;
    }
    
    fetch('/promotions/promo-code/validate/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
        },
        body: JSON.stringify({
            promo_code: promoCode,
            booking_amount: bookingAmount
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.valid) {
            currentPromoCode = promoCode;
            currentDiscount = parseFloat(data.discount_amount);
            showPromoMessage('Promo code applied successfully!', 'success');
            showDiscount(data.discount_amount, data.final_amount);
            updateFinalAmount(data.final_amount);
        } else {
            showPromoMessage(data.error, 'danger');
            clearPromoCode();
        }
    })
    .catch(error => {
        showPromoMessage('Error validating promo code', 'danger');
        console.error('Error:', error);
    });
}

function showPromoMessage(message, type) {
    const messageDiv = document.getElementById('promoCodeMessage');
    messageDiv.innerHTML = `<div class="alert alert-${type}">${message}</div>`;
}

function showDiscount(discountAmount, finalAmount) {
    const discountDisplay = document.getElementById('discountDisplay');
    const discountAmountSpan = document.getElementById('discountAmount');
    
    discountAmountSpan.textContent = `₹${discountAmount}`;
    discountDisplay.style.display = 'block';
}

function updateFinalAmount(finalAmount) {
    // Update your total amount display
    document.getElementById('finalAmount').textContent = `₹${finalAmount}`;
}

function clearPromoCode() {
    currentPromoCode = null;
    currentDiscount = 0;
    document.getElementById('promoCode').value = '';
    document.getElementById('discountDisplay').style.display = 'none';
    // Reset to original amount
    updateFinalAmount(originalAmount);
}

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}
```

### 3. Update Booking Submission

Modify your booking submission to include the promo code:

```javascript
function submitBooking() {
    const formData = new FormData();
    // ... your existing form data ...
    
    if (currentPromoCode) {
        formData.append('promo_code', currentPromoCode);
    }
    
    fetch('/bookings/create/', {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            // Redirect to payment or confirmation
            window.location.href = data.redirect_url;
        } else {
            showError(data.error);
        }
    });
}
```

### 4. Add Promo Code to Booking Model

Update your `Booking` model to track promo code usage:

```python
# In your booking/models.py
from promotions.models import PromoCodeUsage

class Booking(models.Model):
    # ... existing fields ...
    
    @property
    def promo_code_usage(self):
        """Get promo code usage for this booking"""
        try:
            return PromoCodeUsage.objects.get(booking=self)
        except PromoCodeUsage.DoesNotExist:
            return None
    
    @property
    def discount_amount(self):
        """Get discount amount from promo code"""
        usage = self.promo_code_usage
        return usage.discount_amount if usage else 0
    
    @property
    def original_amount(self):
        """Get original amount before discount"""
        usage = self.promo_code_usage
        return usage.original_amount if usage else self.price
```

### 5. Update Booking Views

Modify your booking creation view to handle promo codes:

```python
# In your booking/views.py
from promotions.services import PromotionService

def create_booking(request):
    if request.method == 'POST':
        # ... existing booking creation logic ...
        
        # Handle promo code if provided
        promo_code = request.POST.get('promo_code')
        if promo_code:
            result = PromotionService.apply_promo_code_to_booking(
                promo_code, booking, request.user
            )
            
            if not result['success']:
                return JsonResponse({
                    'success': False,
                    'error': result['error']
                })
        
        # ... continue with payment processing ...
```

## 🎯 Adding Referral System

### 1. Add Referral Code to Signup Form

```html
<!-- Add to your signup form -->
<div class="form-group">
    <label for="referralCode">Referral Code (Optional)</label>
    <input type="text" class="form-control" id="referralCode" name="referral_code" 
           placeholder="Enter referral code if you have one">
    <small class="form-text text-muted">
        Get rewards when you sign up with a referral code!
    </small>
</div>
```

### 2. Process Referral in Signup View

```python
# In your signup view
from promotions.services import PromotionService

def signup(request):
    if request.method == 'POST':
        # ... existing user creation logic ...
        
        # Process referral code if provided
        referral_code = request.POST.get('referral_code')
        if referral_code:
            result = PromotionService.process_referral_signup(
                referral_code, new_user
            )
            
            if result['success']:
                messages.success(request, 
                    f'Welcome! You were referred by {result["referrer"].username}')
        
        # ... continue with signup process ...
```

### 3. Complete Referral on First Booking

```python
# In your booking creation view
def create_booking(request):
    # ... existing logic ...
    
    # Check if this is user's first booking and complete referral
    if booking.user.bookings.count() == 1:
        PromotionService.complete_referral_on_first_booking(booking)
    
    # ... continue with payment ...
```

## 💰 Adding Wallet Integration

### 1. Add Wallet Payment Option

```html
<!-- Add to your payment options -->
<div class="payment-option">
    <input type="radio" name="payment_method" value="wallet" id="walletPayment">
    <label for="walletPayment">
        <i class="fas fa-wallet"></i>
        Wallet Balance: ₹<span id="walletBalance">{{ user.wallet.balance|default:"0.00" }}</span>
    </label>
</div>
```

### 2. Handle Wallet Payment

```python
# In your payment view
from promotions.services import WalletService

def process_payment(request):
    payment_method = request.POST.get('payment_method')
    
    if payment_method == 'wallet':
        # Check wallet balance
        wallet_balance = WalletService.get_wallet_balance(request.user)
        
        if wallet_balance >= booking.price:
            # Deduct from wallet
            success = WalletService.deduct_credit_from_wallet(
                request.user, booking.price, 'booking'
            )
            
            if success:
                booking.status = 'paid'
                booking.save()
                messages.success(request, 'Payment successful using wallet!')
                return redirect('booking:confirmation', booking.id)
            else:
                messages.error(request, 'Insufficient wallet balance')
        else:
            messages.error(request, 'Insufficient wallet balance')
    
    # ... handle other payment methods ...
```

## 🎨 Adding Promotional Offers Display

### 1. Add Offers Section to Homepage

```html
<!-- Add to your homepage -->
<div class="promotional-offers">
    <h2>🎉 Special Offers</h2>
    <div class="offers-grid">
        {% for offer in special_offers %}
        <div class="offer-card">
            <h3>{{ offer.title }}</h3>
            <p>{{ offer.description }}</p>
            <div class="offer-discount">
                {{ offer.discount_value }}{% if offer.discount_type == 'percentage' %}%{% else %}₹{% endif %} off
            </div>
            <a href="{% url 'promotions:promotional_offers' %}" class="btn btn-primary">
                View All Offers
            </a>
        </div>
        {% endfor %}
    </div>
</div>
```

### 2. Add Offers to Context

```python
# In your homepage view
from promotions.models import SpecialOffer

def home(request):
    context = {
        # ... existing context ...
        'special_offers': SpecialOffer.objects.filter(
            is_active=True,
            start_date__lte=timezone.now(),
            end_date__gte=timezone.now()
        )[:3]  # Show top 3 offers
    }
    return render(request, 'home.html', context)
```

## 🔧 Configuration Options

### 1. Customize Promo Code Validation

```python
# In your settings.py
PROMOTION_SETTINGS = {
    'DEFAULT_CURRENCY': 'INR',
    'MIN_BOOKING_AMOUNT': 100.00,
    'MAX_DISCOUNT_PERCENTAGE': 50,
    'PROMO_CODE_LENGTH': 8,
}
```

### 2. Configure Referral Rewards

```python
# In your admin, create a ReferralProgram
# Example configuration:
# - Referrer gets 10% of first booking amount
# - Referee gets 5% off their first booking
# - Minimum booking amount: ₹500
# - Valid for all sports
```

### 3. Set Wallet Limits

```python
# In your settings.py
WALLET_SETTINGS = {
    'MIN_TOPUP_AMOUNT': 100.00,
    'MAX_TOPUP_AMOUNT': 10000.00,
    'REWARD_EXPIRY_DAYS': 90,
}
```

## 📱 Mobile Integration

### 1. Responsive Design

All templates are mobile-responsive with Bootstrap 5. Test on various screen sizes.

### 2. Touch-Friendly Interface

- Large buttons for mobile users
- Swipe gestures for offer carousels
- Optimized form inputs for mobile keyboards

### 3. Progressive Web App Features

- Offline functionality for viewing offers
- Push notifications for new promotions
- App-like experience on mobile devices

## 🧪 Testing Integration

### 1. Test Promo Code Flow

```bash
# Create test promo codes in admin
# Test validation with various amounts
# Test application to bookings
# Verify discount calculations
```

### 2. Test Referral System

```bash
# Create test referral program
# Sign up new users with referral codes
# Make first bookings to complete referrals
# Verify reward distribution
```

### 3. Test Wallet Operations

```bash
# Add credits to test wallets
# Make bookings using wallet balance
# Verify transaction history
# Test insufficient balance scenarios
```

## 🚀 Performance Tips

### 1. Database Optimization

- Add indexes on frequently queried fields
- Use select_related for foreign key relationships
- Implement caching for promotional offers

### 2. Frontend Optimization

- Lazy load promotional content
- Use CDN for static assets
- Implement progressive loading for offers

### 3. API Optimization

- Cache promo code validation results
- Implement rate limiting for validation requests
- Use background tasks for heavy operations

## 🔒 Security Considerations

### 1. Input Validation

- Validate all promo codes server-side
- Sanitize user inputs
- Implement rate limiting for promo code attempts

### 2. Access Control

- Require authentication for sensitive operations
- Validate user permissions for admin actions
- Log all promotional activities

### 3. Data Protection

- Encrypt sensitive wallet information
- Implement audit trails for transactions
- Regular security audits

## 📞 Support & Troubleshooting

### Common Issues

1. **Promo codes not working**: Check validity dates and usage limits
2. **Referrals not completing**: Verify first booking logic
3. **Wallet balance issues**: Check transaction logs and atomic operations

### Debug Mode

Enable debug mode to see detailed error messages:

```python
DEBUG = True
```

### Logging

Add logging for promotional operations:

```python
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'DEBUG',
            'class': 'logging.FileHandler',
            'filename': 'promotions.log',
        },
    },
    'loggers': {
        'promotions': {
            'handlers': ['file'],
            'level': 'DEBUG',
            'propagate': True,
        },
    },
}
```

---

**Need Help?** Check the main README.md or create an issue in the repository.

# booking/payment_config.py
import os
from django.conf import settings

# Payment Configuration
PAYMENT_CONFIG = {
    # Stripe Configuration
    'STRIPE_PUBLISHABLE_KEY': os.environ.get('STRIPE_PUBLISHABLE_KEY', ''),
    'STRIPE_SECRET_KEY': os.environ.get('STRIPE_SECRET_KEY', ''),
    'STRIPE_WEBHOOK_SECRET': os.environ.get('STRIPE_WEBHOOK_SECRET', ''),
    
    # Payment Settings
    'PAYMENT_HOLD_MINUTES': 7,  # How long to hold slot for payment
    'CURRENCY': 'INR',
    'CURRENCY_SYMBOL': '₹',
    
    # Auto-cleanup settings
    'AUTO_CLEANUP_ENABLED': True,
    'CLEANUP_INTERVAL_MINUTES': 5,  # How often to run cleanup
    
    # Test mode settings
    'TEST_MODE': os.environ.get('PAYMENT_TEST_MODE', 'true').lower() == 'true',
    'TEST_CARD_NUMBERS': [
        '4242424242424242',  # Visa
        '4000056655665556',  # Visa (debit)
        '5555555555554444',  # Mastercard
        '2223003122003222',  # Mastercard (2-series)
        '5200828282828210',  # Mastercard (debit)
        '5105105105105100',  # Mastercard (prepaid)
        '378282246310005',   # American Express
        '371449635398431',   # American Express
    ],
    
    # Webhook settings
    'WEBHOOK_ENDPOINT': '/payment/webhook/',
    'WEBHOOK_TIMEOUT': 30,  # seconds
    
    # Error handling
    'MAX_RETRY_ATTEMPTS': 3,
    'RETRY_DELAY_SECONDS': 5,
}

# Environment-specific overrides
if hasattr(settings, 'DEBUG') and settings.DEBUG:
    PAYMENT_CONFIG.update({
        'TEST_MODE': True,
        'PAYMENT_HOLD_MINUTES': 10,  # Longer hold time in development
    })

# Production overrides
if hasattr(settings, 'PRODUCTION') and settings.PRODUCTION:
    PAYMENT_CONFIG.update({
        'TEST_MODE': False,
        'AUTO_CLEANUP_ENABLED': True,
        'CLEANUP_INTERVAL_MINUTES': 1,  # More frequent cleanup in production
    })

def get_payment_config(key, default=None):
    """Get payment configuration value"""
    return PAYMENT_CONFIG.get(key, default)

def is_test_mode():
    """Check if payment system is in test mode"""
    return PAYMENT_CONFIG.get('TEST_MODE', True)

def get_stripe_keys():
    """Get Stripe API keys"""
    return {
        'publishable_key': PAYMENT_CONFIG.get('STRIPE_PUBLISHABLE_KEY'),
        'secret_key': PAYMENT_CONFIG.get('STRIPE_SECRET_KEY'),
        'webhook_secret': PAYMENT_CONFIG.get('STRIPE_WEBHOOK_SECRET'),
    }

def get_currency_info():
    """Get currency information"""
    return {
        'code': PAYMENT_CONFIG.get('CURRENCY', 'INR'),
        'symbol': PAYMENT_CONFIG.get('CURRENCY_SYMBOL', '₹'),
    }

def get_hold_duration():
    """Get payment hold duration in minutes"""
    return PAYMENT_CONFIG.get('PAYMENT_HOLD_MINUTES', 7)

def get_cleanup_settings():
    """Get cleanup configuration"""
    return {
        'enabled': PAYMENT_CONFIG.get('AUTO_CLEANUP_ENABLED', True),
        'interval_minutes': PAYMENT_CONFIG.get('CLEANUP_INTERVAL_MINUTES', 5),
    }

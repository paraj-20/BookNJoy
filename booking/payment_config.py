# booking/payment_config.py
import os
from django.conf import settings

# Payment Configuration
PAYMENT_CONFIG = {
    # PhonePe Configuration - Get from Django settings
    'PHONEPE_MERCHANT_ID': getattr(settings, 'PHONEPE_MERCHANT_ID', 'PGTESTPAYUAT'),
    'PHONEPE_MERCHANT_USER_ID': getattr(settings, 'PHONEPE_MERCHANT_USER_ID', 'MUID123'),
    'PHONEPE_SALT_KEY': getattr(settings, 'PHONEPE_SALT_KEY', '099eb0cd-02cf-4e2a-8aca-3e6c6aff0399'),
    'PHONEPE_SALT_INDEX': getattr(settings, 'PHONEPE_SALT_INDEX', '1'),
    'PHONEPE_BASE_URL': getattr(settings, 'PHONEPE_BASE_URL', 'https://api-preprod.phonepe.com/apis/pg-sandbox'),
    
    # Payment Settings
    'PAYMENT_HOLD_MINUTES': 7,  # How long to hold slot for payment
    'CURRENCY': 'INR',
    'CURRENCY_SYMBOL': 'Rs.',
    
    # Auto-cleanup settings
    'AUTO_CLEANUP_ENABLED': True,
    'CLEANUP_INTERVAL_MINUTES': 5,  # How often to run cleanup
    
    # Test mode settings
    'TEST_MODE': getattr(settings, 'PAYMENT_TEST_MODE', True),
    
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


def get_currency_info():
    """Get currency information"""
    return {
        'code': PAYMENT_CONFIG.get('CURRENCY', 'INR'),
        'symbol': PAYMENT_CONFIG.get('CURRENCY_SYMBOL', 'Rs.'),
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

def get_phonepe_keys():
    """Get PhonePe API keys"""
    return {
        'merchant_id': PAYMENT_CONFIG.get('PHONEPE_MERCHANT_ID'),
        'merchant_user_id': PAYMENT_CONFIG.get('PHONEPE_MERCHANT_USER_ID'),
        'salt_key': PAYMENT_CONFIG.get('PHONEPE_SALT_KEY'),
        'salt_index': PAYMENT_CONFIG.get('PHONEPE_SALT_INDEX'),
        'base_url': PAYMENT_CONFIG.get('PHONEPE_BASE_URL'),
    }

def is_phonepe_configured():
    """Check if PhonePe is properly configured"""
    # Always return True in demo mode
    if getattr(settings, 'PHONEPE_DEMO_MODE', True):
        return True
    
    keys = get_phonepe_keys()
    return bool(keys['merchant_id'] and keys['merchant_user_id'] and keys['salt_key'])

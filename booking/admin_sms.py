# booking/admin_sms.py
from django.contrib import admin
from django.utils.html import format_html
from django.urls import path
from django.shortcuts import render, redirect
from django.contrib import messages
from django.conf import settings
from .sms_service import sms_service
import logging

logger = logging.getLogger(__name__)

class SMSAdminMixin:
    """Mixin to add SMS functionality to admin"""
    
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('sms-settings/', self.admin_view(self.sms_settings_view), name='sms_settings'),
            path('test-sms/', self.admin_view(self.test_sms_view), name='test_sms'),
        ]
        return custom_urls + urls
    
    def sms_settings_view(self, request):
        """SMS settings configuration view"""
        context = {
            'title': 'SMS Settings',
            'sms_enabled': getattr(settings, 'TWILIO_SMS_ENABLED', False),
            'account_sid': getattr(settings, 'TWILIO_ACCOUNT_SID', ''),
            'auth_token': getattr(settings, 'TWILIO_AUTH_TOKEN', ''),
            'phone_number': getattr(settings, 'TWILIO_PHONE_NUMBER', ''),
            'service_status': sms_service.enabled,
            'client_status': sms_service.client is not None,
        }
        
        if request.method == 'POST':
            # Handle SMS test
            if 'test_sms' in request.POST:
                phone = request.POST.get('test_phone')
                message = request.POST.get('test_message', 'Test SMS from BookNJoy Admin')
                
                if phone:
                    success, result = sms_service.test_sms(phone, message)
                    if success:
                        messages.success(request, f'SMS sent successfully to {phone}')
                    else:
                        messages.error(request, f'SMS failed: {result}')
                else:
                    messages.error(request, 'Please provide a phone number')
                
                return redirect('admin:sms_settings')
        
        return render(request, 'admin/sms_settings.html', context)
    
    def test_sms_view(self, request):
        """Test SMS view"""
        return redirect('admin:sms_settings')
    
    def sms_status(self, obj):
        """Display SMS service status in admin list"""
        if sms_service.enabled and sms_service.client:
            return format_html('<span style="color: green;">✅ Active</span>')
        else:
            return format_html('<span style="color: red;">❌ Inactive</span>')
    sms_status.short_description = 'SMS Status'

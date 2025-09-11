# booking/forms_offline.py
from django import forms
from .models import OfflineBooking


class OfflineBookingForm(forms.ModelForm):
    """Form for creating offline bookings"""
    
    class Meta:
        model = OfflineBooking
        fields = ['customer_name', 'customer_email', 'customer_phone']
        widgets = {
            'customer_name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Enter customer name',
                'required': True,
                'autocomplete': 'name'
            }),
            'customer_email': forms.EmailInput(attrs={
                'class': 'form-input',
                'placeholder': 'Enter customer email',
                'required': True,
                'autocomplete': 'email'
            }),
            'customer_phone': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Enter customer phone (optional)',
                'autocomplete': 'tel',
                'pattern': '[0-9]{10,15}',
                'title': 'Please enter a valid phone number (10-15 digits)'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['customer_name'].label = 'Customer Name'
        self.fields['customer_email'].label = 'Customer Email'
        self.fields['customer_phone'].label = 'Customer Phone (Optional)'
        
        # Add required attribute
        self.fields['customer_name'].required = True
        self.fields['customer_email'].required = True
        self.fields['customer_phone'].required = False
    
    def clean_customer_email(self):
        email = self.cleaned_data.get('customer_email')
        if email:
            # Normalize email (lowercase)
            email = email.lower().strip()
            # Basic email validation
            if '@' not in email or '.' not in email.split('@')[-1]:
                raise forms.ValidationError("Please enter a valid email address.")
        return email
    
    def clean_customer_phone(self):
        phone = self.cleaned_data.get('customer_phone')
        if phone:
            # Basic phone validation (digits only, 10-15 digits)
            phone_digits = ''.join(filter(str.isdigit, phone))
            if len(phone_digits) < 10 or len(phone_digits) > 15:
                raise forms.ValidationError("Please enter a valid phone number (10-15 digits).")
        return phone

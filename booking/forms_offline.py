# booking/forms_offline.py
from django import forms
from .models import OfflineBooking


class OfflineBookingForm(forms.ModelForm):
    """Form for creating offline bookings"""
    
    # Override the email field to use CharField instead of EmailField to avoid Django's built-in validation
    customer_email = forms.CharField(
        max_length=254,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Enter customer email',
            'required': True,
            'autocomplete': 'email',
            'type': 'email'
        })
    )
    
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
        
        # If no email is provided or just whitespace, let Django handle the required field validation
        if not email or not email.strip():
            # Return None to let Django's required field validation handle it
            return None
        
        # Normalize email (lowercase and strip whitespace)
        email = email.lower().strip()
        
        # Very basic email validation - just check for @ and .
        if '@' not in email:
            raise forms.ValidationError("Email address must contain an @ symbol.")
        
        if '.' not in email:
            raise forms.ValidationError("Email address must contain a dot (e.g., example.com).")
        
        # Check that @ comes before the last dot
        at_index = email.find('@')
        last_dot_index = email.rfind('.')
        
        if at_index >= last_dot_index:
            raise forms.ValidationError("Email address format is invalid.")
        
        # Check for reasonable length
        if len(email) > 254:
            raise forms.ValidationError("Email address is too long.")
        
        if len(email) < 5:  # minimum reasonable length
            raise forms.ValidationError("Email address is too short.")
            
        return email
    
    def clean_customer_phone(self):
        phone = self.cleaned_data.get('customer_phone')
        if phone:
            # Basic phone validation (digits only, 10-15 digits)
            phone_digits = ''.join(filter(str.isdigit, phone))
            if len(phone_digits) < 10 or len(phone_digits) > 15:
                raise forms.ValidationError("Please enter a valid phone number (10-15 digits).")
        return phone

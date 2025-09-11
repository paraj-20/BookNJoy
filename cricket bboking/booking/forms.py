# booking/forms.py
from django import forms
from .models import Turf, MediaAsset, SportCategory, TurfUnit, Session, DayType, PricingMatrix
from django.contrib.auth import get_user_model

# --- Widget to allow multiple uploads ---
class MultiFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


# --- Unit Management Forms ---
class TurfUnitForm(forms.ModelForm):
    """Form for creating/editing turf units"""
    class Meta:
        model = TurfUnit
        fields = ['name', 'description', 'is_active', 'order']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
                'placeholder': 'e.g., Court 1, Court 2, Field A'
            }),
            'description': forms.Textarea(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
                'rows': 3,
                'placeholder': 'Additional details about this unit'
            }),
            'order': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
                'min': 0
            }),
        }


class TurfUnitInlineFormSet(forms.BaseInlineFormSet):
    """Inline formset for turf units within turf form"""
    def clean(self):
        super().clean()
        names = []
        for form in self.forms:
            if form.cleaned_data and not form.cleaned_data.get('DELETE'):
                name = form.cleaned_data.get('name')
                if name:
                    if name in names:
                        raise forms.ValidationError(f"Unit name '{name}' must be unique within this turf.")
                    names.append(name)


class PricingMatrixForm(forms.ModelForm):
    """Form for creating/editing pricing matrix entries"""
    class Meta:
        model = PricingMatrix
        fields = ['unit', 'session', 'day_type', 'price', 'is_active']
        widgets = {
            'price': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
                'min': 0,
                'step': 0.01
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filter units to only show active ones
        self.fields['unit'].queryset = TurfUnit.objects.filter(is_active=True)
        self.fields['session'].queryset = Session.objects.filter(is_active=True)
        self.fields['day_type'].queryset = DayType.objects.filter(is_active=True)


# --- Auth / OTP ---
class SignupForm(forms.Form):
    username = forms.CharField(
        max_length=150, 
        label='Username',
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter your username',
            'autocomplete': 'username'
        })
    )
    full_name = forms.CharField(
        max_length=150, 
        label='Full name',
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter your full name',
            'autocomplete': 'name'
        })
    )
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter your email address',
            'autocomplete': 'email'
        })
    )
    password1 = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'w-full pl-10 pr-12 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Create a strong password',
            'autocomplete': 'new-password'
        }), 
        label='Password'
    )
    password2 = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'w-full pl-10 pr-12 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Confirm your password',
            'autocomplete': 'new-password'
        }), 
        label='Confirm Password'
    )

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if username:
            from django.contrib.auth.models import User
            if User.objects.filter(username=username).exists():
                raise forms.ValidationError("This username is already taken. Please choose a different one.")
        return username
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email:
            from django.contrib.auth.models import User
            if User.objects.filter(email=email).exists():
                raise forms.ValidationError("This email address is already registered. Please use a different email or try logging in.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')
        
        if password1 and password2:
            if password1 != password2:
                raise forms.ValidationError("Passwords don't match")
            if len(password1) < 8:
                raise forms.ValidationError("Password must be at least 8 characters long")
        
        return cleaned_data


class OTPVerifyForm(forms.Form):
    code = forms.CharField(
        max_length=6, 
        label='OTP Code',
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter 6-digit OTP',
            'maxlength': '6',
            'pattern': '[0-9]{6}'
        })
    )
    
    def clean_code(self):
        code = self.cleaned_data.get('code', '').strip()
        if not code:
            raise forms.ValidationError('Please enter the OTP code.')
        if not code.isdigit():
            raise forms.ValidationError('OTP must contain only numbers.')
        if len(code) != 6:
            raise forms.ValidationError('OTP must be exactly 6 digits.')
        return code


# --------------------
# Login with OTP Forms
# --------------------
class LoginWithOtpForm(forms.Form):
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter your email address',
            'autocomplete': 'email'
        })
    )


class LoginOtpVerifyForm(forms.Form):
    code = forms.CharField(
        max_length=6, 
        label='OTP Code',
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200 text-center text-lg font-mono',
            'placeholder': '000000',
            'maxlength': '6',
            'pattern': '[0-9]{6}'
        })
    )


# --------------------
# Forgot Password Forms
# --------------------
class ForgotPasswordForm(forms.Form):
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter your email address',
            'autocomplete': 'email'
        })
    )


class ResetPasswordForm(forms.Form):
    password1 = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'w-full pl-10 pr-12 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter new password',
            'autocomplete': 'new-password'
        }), 
        label='New Password'
    )
    password2 = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'w-full pl-10 pr-12 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Confirm new password',
            'autocomplete': 'new-password'
        }), 
        label='Confirm New Password'
    )

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')
        
        if password1 and password2:
            if password1 != password2:
                raise forms.ValidationError("Passwords don't match")
            if len(password1) < 8:
                raise forms.ValidationError("Password must be at least 8 characters long")
        
        return cleaned_data


# --- Owner Signup Forms ---
class OwnerSignupForm(forms.Form):
    # Basic user info
    username = forms.CharField(
        max_length=150, 
        label='Username',
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Choose a unique username',
            'autocomplete': 'username'
        })
    )
    full_name = forms.CharField(
        max_length=150, 
        label='Full Name',
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter your full name',
            'autocomplete': 'name'
        })
    )
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter your email address',
            'autocomplete': 'email'
        })
    )
    phone = forms.CharField(
        max_length=15, 
        label='Phone Number',
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter your phone number (optional)',
            'autocomplete': 'tel'
        })
    )
    password1 = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'w-full pl-10 pr-12 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Create a strong password',
            'autocomplete': 'new-password'
        }), 
        label='Password'
    )
    password2 = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'w-full pl-10 pr-12 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Confirm your password',
            'autocomplete': 'new-password'
        }), 
        label='Confirm Password'
    )
    
    # Business details
    business_name = forms.CharField(
        max_length=200, 
        label='Turf Name',
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter your turf name',
            'autocomplete': 'organization'
        })
    )
    business_address = forms.CharField(
        label='Address',
        widget=forms.Textarea(attrs={
            'class': 'w-full pl-4 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter your complete address',
            'rows': 3
        })
    )
    business_phone = forms.CharField(
        max_length=15, 
        label='Owner Contact Number',
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter your contact number',
            'autocomplete': 'tel'
        })
    )
    business_email = forms.EmailField(
        label='Email ID',
        widget=forms.EmailInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter your email address',
            'autocomplete': 'email'
        })
    )
    
    # Location details
    city = forms.CharField(
        max_length=100,
        label='City',
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter city name',
            'autocomplete': 'address-level2'
        })
    )
    area = forms.CharField(
        max_length=100,
        label='Area',
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter area/locality name',
            'autocomplete': 'address-level1'
        })
    )
    pincode = forms.CharField(
        max_length=10,
        label='Pincode',
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter pincode',
            'autocomplete': 'postal-code'
        })
    )
    
    # Additional info
    experience_years = forms.IntegerField(
        label='Years of Experience',
        min_value=0,
        max_value=50,
        initial=0,
        widget=forms.NumberInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Years of experience in turf business'
        })
    )
    description = forms.CharField(
        label='Business Description',
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'w-full pl-4 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Tell us about your business, facilities, etc. (optional)',
            'rows': 4
        })
    )

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')
        
        if password1 and password2:
            if password1 != password2:
                raise forms.ValidationError("Passwords don't match")
            if len(password1) < 8:
                raise forms.ValidationError("Password must be at least 8 characters long")
        
        # Check if username already exists
        username = cleaned_data.get('username')
        if username:
            from django.contrib.auth.models import User
            from .models import OwnerSignupRequest
            
            if User.objects.filter(username=username).exists():
                raise forms.ValidationError("This username is already taken. Please choose a different one.")
            
            if OwnerSignupRequest.objects.filter(username=username).exists():
                raise forms.ValidationError("This username already has a pending owner request. Please choose a different one.")
        
        # Check if email already exists
        email = cleaned_data.get('email')
        if email:
            from django.contrib.auth.models import User
            from .models import OwnerSignupRequest
            
            if User.objects.filter(email=email).exists():
                raise forms.ValidationError("This email address is already registered. Please use a different email or try logging in.")
            
            if OwnerSignupRequest.objects.filter(email=email).exists():
                raise forms.ValidationError("This email address already has a pending owner request. Please use a different email.")
        
        return cleaned_data


class OwnerSignupVerifyForm(forms.Form):
    code = forms.CharField(
        max_length=6, 
        label='OTP Code',
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter 6-digit OTP',
            'maxlength': '6',
            'pattern': '[0-9]{6}'
        })
    )
    
    def clean_code(self):
        code = self.cleaned_data.get('code', '').strip()
        if not code:
            raise forms.ValidationError('Please enter the OTP code.')
        if not code.isdigit():
            raise forms.ValidationError('OTP must contain only numbers.')
        if len(code) != 6:
            raise forms.ValidationError('OTP must be exactly 6 digits.')
        return code


# --- Bulk slot generation ---
class BulkSlotForm(forms.Form):
    turf = forms.ModelChoiceField(
        queryset=Turf.objects.all(),
        widget=forms.Select(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200'
        })
    )
    units = forms.ModelMultipleChoiceField(
        queryset=TurfUnit.objects.none(),
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'w-full space-y-2'}),
        help_text="Select units to generate slots for"
    )
    start_date = forms.DateField(
        widget=forms.DateInput(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'type': 'date'
        })
    )
    end_date = forms.DateField(
        widget=forms.DateInput(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'type': 'date'
        })
    )
    start_time = forms.TimeField(
        initial='06:00',
        widget=forms.TimeInput(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'type': 'time'
        })
    )
    end_time = forms.TimeField(
        initial='22:00',
        widget=forms.TimeInput(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'type': 'time'
        })
    )
    slot_duration = forms.ChoiceField(
        choices=[
            (60, '1 hour'),
            (120, '2 hours'),
            (180, '3 hours'),
            (240, '4 hours'),
        ],
        initial=60,
        widget=forms.Select(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200'
        })
    )
    include_weekdays = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'w-4 h-4 text-cyan-600 border-gray-300 rounded focus:ring-cyan-500'})
    )
    include_weekends = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'w-4 h-4 text-cyan-600 border-gray-300 rounded focus:ring-cyan-500'})
    )
    
    # Enhanced pricing options
    pricing_mode = forms.ChoiceField(
        choices=[
            ('auto', 'Auto-pricing (use pricing matrix)'),
            ('template', 'Use pricing template')
        ],
        initial='auto',
        widget=forms.Select(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200'
        })
    )
    
    
    # Advanced options
    skip_existing = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'mr-2'}),
        help_text="Skip slots that already exist"
    )
    create_holiday_slots = forms.BooleanField(
        required=False,
        initial=False,
        widget=forms.CheckboxInput(attrs={'class': 'mr-2'}),
        help_text="Create special slots for holidays"
    )
    create_all_new = forms.BooleanField(
        required=False,
        initial=False,
        widget=forms.CheckboxInput(attrs={'class': 'mr-2 text-red-600 border-gray-300 rounded focus:ring-red-500'}),
        help_text="Remove all existing slots and create new ones (WARNING: This will delete non-booked slots)"
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set initial units queryset to empty - will be populated in view
        self.fields['units'].queryset = TurfUnit.objects.none()
    
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')
        create_all_new = cleaned_data.get('create_all_new')
        skip_existing = cleaned_data.get('skip_existing')
        
        if start_date and end_date and start_date > end_date:
            raise forms.ValidationError("Start date must be before or equal to end date.")
        
        # Handle 24-hour slot logic (00:00 to 23:59)
        if start_time and end_time:
            # Check if it's 24-hour slots (00:00 to 23:59)
            is_24_hour = (start_time.hour == 0 and start_time.minute == 0 and 
                         end_time.hour == 23 and end_time.minute == 59)
            
            if is_24_hour:
                # For 24-hour slots, treat as 00:00 to 24:00 (next day)
                # This will be handled in the view logic
                pass
            elif start_time >= end_time:
                raise forms.ValidationError("Start time must be before end time.")
        
        # Validate create_all_new and skip_existing are not both checked
        if create_all_new and skip_existing:
            raise forms.ValidationError("Cannot both 'Create All New' and 'Skip existing slots' at the same time.")
        
        return cleaned_data


# --- Admin/Owner: Sports categories ---
class SportCategoryForm(forms.ModelForm):
    class Meta:
        model = SportCategory
        fields = ["name"]
        widgets = {
            "name": forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
                'placeholder': 'Enter sport category name'
            })
        }


# --- Admin: Turf create/edit (with multi image/video upload) ---
class TurfForm(forms.ModelForm):
    images = forms.FileField(
        widget=MultiFileInput(attrs={
            "multiple": True,
            "class": "w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200"
        }),
        required=False,
        help_text="Upload multiple images/videos (optional).",
    )

    class Meta:
        model = Turf
        fields = [
            "owner",
            "name",
            "city",
            "location",
            "latitude",
            "longitude",
            "description",
            "default_price_per_hour",
            "categories",
            "main_image",
        ]
        widgets = {
            "owner": forms.Select(attrs={'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200'}),
            "name": forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
                'placeholder': 'Enter turf name'
            }),
            "city": forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
                'placeholder': 'Enter city name'
            }),
            "location": forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
                'placeholder': 'Enter detailed address/location'
            }),
            "latitude": forms.NumberInput(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
                'step': 'any',
                'placeholder': 'e.g., 28.6139'
            }),
            "longitude": forms.NumberInput(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
                'step': 'any',
                'placeholder': 'e.g., 77.2090'
            }),
            "description": forms.Textarea(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
                'rows': 4,
                'placeholder': 'Describe your turf...'
            }),
            "default_price_per_hour": forms.NumberInput(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
                'step': '0.01',
                'placeholder': '0.00'
            }),
            "categories": forms.CheckboxSelectMultiple(attrs={'class': 'w-full space-y-2'}),
            "main_image": forms.FileInput(attrs={'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200'}),
        }


# --- Owner: limited editable fields (also can set main image & categories) ---
class OwnerTurfForm(forms.ModelForm):
    class Meta:
        model = Turf
        fields = [
            "name",
            "city",
            "location",
            "latitude",
            "longitude",
            "description",
            "default_price_per_hour",
            "categories",
            "main_image",
        ]
        widgets = {
            "name": forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
                'placeholder': 'Enter turf name'
            }),
            "city": forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
                'placeholder': 'Enter city name'
            }),
            "location": forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
                'placeholder': 'Enter detailed address/location'
            }),
            "latitude": forms.NumberInput(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
                'placeholder': 'e.g., 28.6139',
                'step': 'any'
            }),
            "longitude": forms.NumberInput(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
                'placeholder': 'e.g., 77.2090',
                'step': 'any'
            }),
            "description": forms.Textarea(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
                'rows': 4,
                'placeholder': 'Describe your turf...'
            }),
            "default_price_per_hour": forms.NumberInput(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
                'placeholder': '0.00'
            }),
            "categories": forms.CheckboxSelectMultiple(attrs={'class': 'w-full space-y-2'}),
            "main_image": forms.FileInput(attrs={'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200'}),
        }


# --- Media upload (photo/video) shown on turf page, sent to admin queue ---
class MediaAssetForm(forms.ModelForm):
    class Meta:
        model = MediaAsset
        fields = ["file", "caption"]
        widgets = {
            "file": forms.ClearableFileInput(attrs={
                "class": "w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200",
            }),
            "caption": forms.TextInput(attrs={
                "class": "w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200",
                "placeholder": "Add a short caption",
            }),
        }

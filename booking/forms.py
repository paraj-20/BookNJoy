# booking/forms.py
from django import forms
from .models import Turf, MediaAsset, SportCategory, TurfUnit, Session, DayType, PricingMatrix
from django.contrib.auth import get_user_model
from datetime import time
from .widgets import Time24HourWidget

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
    phone = forms.CharField(
        max_length=15,
        label='Phone Number',
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter your phone number',
            'autocomplete': 'tel'
        }),
        required=False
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
    # Business details
    full_name = forms.CharField(
        max_length=150, 
        label='Full Name',
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter your full name',
            'autocomplete': 'name'
        })
    )
    business_name = forms.CharField(
        max_length=200, 
        label='Turf Name',
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter your turf name',
            'autocomplete': 'organization'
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
    country = forms.CharField(
        max_length=100,
        label='Country',
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter country name',
            'autocomplete': 'country-name'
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
        # Auto-generated fields validation is handled in the view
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
        help_text="Select units to generate slots for",
        required=False  # Make it optional to avoid validation errors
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
    start_time = forms.CharField(
        initial='06:00',
        widget=Time24HourWidget(attrs={
            'class': 'w-full'
        }, max_hour=23),  # Max hour 23 for start time
        help_text="Select start time in 24-hour format (0:00 to 23:59)"
    )
    end_time = forms.CharField(
        initial='22:00',
        widget=Time24HourWidget(attrs={
            'class': 'w-full'
        }, max_hour=23),  # Max hour 23, so 23:59 represents 24:00 (midnight)
        help_text="Select end time in 24-hour format (0:00 to 23:59). Use 23:59 for slots ending at midnight (24:00)."
    )
    
    def clean_start_time(self):
        """Clean and validate start_time"""
        start_time_str = self.cleaned_data.get('start_time', '00:00')
        try:
            parts = start_time_str.split(':')
            hour = int(parts[0])
            minute = int(parts[1]) if len(parts) > 1 else 0
            
            # Validate
            if hour < 0 or hour > 24:
                raise forms.ValidationError("Hour must be between 0 and 24")
            if minute < 0 or minute > 59:
                raise forms.ValidationError("Minute must be between 0 and 59")
            if hour == 24 and minute > 0:
                raise forms.ValidationError("24:00 is the maximum time. Use 23:59 or earlier for times within the day")
            
            return start_time_str
        except (ValueError, IndexError):
            raise forms.ValidationError("Invalid time format. Use HH:MM format (e.g., 06:00, 23:30, 24:00)")
    
    def clean_end_time(self):
        """Clean and validate end_time"""
        end_time_str = self.cleaned_data.get('end_time', '00:00')
        try:
            parts = end_time_str.split(':')
            hour = int(parts[0])
            minute = int(parts[1]) if len(parts) > 1 else 0
            
            # Validate
            if hour < 0 or hour > 24:
                raise forms.ValidationError("Hour must be between 0 and 24")
            if minute < 0 or minute > 59:
                raise forms.ValidationError("Minute must be between 0 and 59")
            if hour == 24 and minute > 0:
                raise forms.ValidationError("24:00 is the maximum time. Use 23:59 or earlier for times within the day")
            
            return end_time_str
        except (ValueError, IndexError):
            raise forms.ValidationError("Invalid time format. Use HH:MM format (e.g., 06:00, 23:30, 24:00)")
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
        
        # Handle 24-hour slot logic (00:00 to 23:59 or 24:00)
        if start_time and end_time:
            # Parse string times to compare
            def parse_time_for_validation(time_str):
                """Parse time string to get hour and minute"""
                if isinstance(time_str, str):
                    parts = time_str.split(':')
                    hour = int(parts[0]) if parts[0] else 0
                    minute = int(parts[1]) if len(parts) > 1 and parts[1] else 0
                    return hour, minute
                return None, None
            
            start_hour, start_minute = parse_time_for_validation(start_time)
            end_hour, end_minute = parse_time_for_validation(end_time)
            
            # Check if it's 24-hour slots (00:00 to 23:59 or 24:00)
            is_24_hour = (start_hour == 0 and start_minute == 0 and 
                         ((end_hour == 23 and end_minute == 59) or (end_hour == 24 and end_minute == 0)))
            
            if is_24_hour:
                # For 24-hour slots, treat as 00:00 to 24:00 (next day)
                # This will be handled in the view logic
                pass
            else:
                # Compare times as strings or convert to comparable format
                # For validation, convert to minutes from midnight
                start_minutes = start_hour * 60 + start_minute if start_hour is not None else 0
                # Handle 24:00 as 1440 minutes (24 * 60)
                end_minutes = (end_hour * 60 + end_minute) if end_hour is not None and end_hour < 24 else (24 * 60) if end_hour == 24 else 0
                
                if start_minutes >= end_minutes:
                    raise forms.ValidationError("Start time must be before end time.")
        
        # Validate create_all_new and skip_existing are not both checked
        if create_all_new and skip_existing:
            raise forms.ValidationError("Cannot both 'Create All New' and 'Skip existing slots' at the same time.")
        
        # Validate units are selected if they exist for the turf
        units = cleaned_data.get('units')
        turf = cleaned_data.get('turf')
        if turf and (not units or len(units) == 0):
            # Check if turf has units - if it does, require at least one unit
            if turf.turf_units.filter(is_active=True).exists():
                raise forms.ValidationError("Please select at least one unit to create slots for.")
        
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


# --- Profile Update Form ---
class ProfileUpdateForm(forms.Form):
    """Form for updating user email and password"""
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter your email'
        })
    )
    current_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter current password (required for password change)'
        })
    )
    new_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter new password'
        }),
        min_length=8,
        help_text="Password must be at least 8 characters long"
    )
    confirm_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Confirm new password'
        })
    )
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email and self.user:
            # Check if email is being changed
            if email != self.user.email:
                # Check if new email already exists
                User = get_user_model()
                if User.objects.filter(email=email).exclude(id=self.user.id).exists():
                    raise forms.ValidationError("This email is already in use.")
        return email
    
    def clean(self):
        cleaned_data = super().clean()
        current_password = cleaned_data.get('current_password')
        new_password = cleaned_data.get('new_password')
        confirm_password = cleaned_data.get('confirm_password')
        
        # If user wants to change password, all password fields are required
        if new_password or confirm_password or current_password:
            if not current_password:
                raise forms.ValidationError({
                    'current_password': 'Current password is required to change your password.'
                })
            if not new_password:
                raise forms.ValidationError({
                    'new_password': 'Please enter a new password.'
                })
            if not confirm_password:
                raise forms.ValidationError({
                    'confirm_password': 'Please confirm your new password.'
                })
            
            # Verify current password
            if not self.user.check_password(current_password):
                raise forms.ValidationError({
                    'current_password': 'Current password is incorrect.'
                })
            
            # Check if passwords match
            if new_password != confirm_password:
                raise forms.ValidationError({
                    'confirm_password': 'Passwords do not match.'
                })
            
            # Check password strength
            if len(new_password) < 8:
                raise forms.ValidationError({
                    'new_password': 'Password must be at least 8 characters long.'
                })
        
        return cleaned_data

from django import forms
from django.core.exceptions import ValidationError
from .models import PricingMatrix, TurfUnit, Session, DayType, Turf

class PricingMatrixForm(forms.ModelForm):
    """Form for creating and editing pricing matrix entries"""
    
    class Meta:
        model = PricingMatrix
        fields = ['unit', 'session', 'day_type', 'price', 'is_active']
        widgets = {
            'unit': forms.Select(attrs={
                'class': 'form-control',
                'style': 'width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px;'
            }),
            'session': forms.Select(attrs={
                'class': 'form-control',
                'style': 'width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px;'
            }),
            'day_type': forms.Select(attrs={
                'class': 'form-control',
                'style': 'width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px;'
            }),
            'price': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
                'style': 'width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px;'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
                'style': 'margin-right: 8px;'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Filter units to only show active ones
        self.fields['unit'].queryset = TurfUnit.objects.filter(is_active=True).select_related('turf')
        
        # Filter sessions to only show active ones
        self.fields['session'].queryset = Session.objects.filter(is_active=True)
        
        # Filter day types to only show active ones
        self.fields['day_type'].queryset = DayType.objects.filter(is_active=True)
        
        # Add help text
        self.fields['unit'].help_text = "Select the turf unit for this pricing rule"
        self.fields['session'].help_text = "Select the time session (morning, afternoon, evening, night)"
        self.fields['day_type'].help_text = "Select the day type (weekday or weekend)"
        self.fields['price'].help_text = "Enter the price per hour in Rs."
        self.fields['is_active'].help_text = "Check to make this pricing rule active"
    
    def clean(self):
        cleaned_data = super().clean()
        unit = cleaned_data.get('unit')
        session = cleaned_data.get('session')
        day_type = cleaned_data.get('day_type')
        
        # Check for duplicate pricing entries
        if unit and session and day_type:
            existing = PricingMatrix.objects.filter(
                unit=unit,
                session=session,
                day_type=day_type
            )
            
            # If editing, exclude current instance
            if self.instance.pk:
                existing = existing.exclude(pk=self.instance.pk)
            
            if existing.exists():
                raise ValidationError(
                    f"A pricing entry already exists for {unit.name} - {session.name} - {day_type.name}. "
                    "Please edit the existing entry instead."
                )
        
        return cleaned_data
    
    def clean_price(self):
        price = self.cleaned_data.get('price')
        if price is not None and price < 0:
            raise ValidationError("Price cannot be negative.")
        if price is not None and price > 10000:
            raise ValidationError("Price seems too high. Please verify the amount.")
        return price


class PricingEntryForm(forms.Form):
    """Form for creating pricing entries with separate time categories"""
    turf = forms.ModelChoiceField(
        queryset=Turf.objects.all(),
        empty_label="Select a Turf",
        widget=forms.Select(attrs={'class': 'form-select block w-full mt-1', 'hx-get': '/owner/pricing/get-units/', 'hx-target': '#id_unit_container', 'hx-trigger': 'change'})
    )
    unit = forms.ModelChoiceField(
        queryset=TurfUnit.objects.none(), # Will be populated via AJAX
        empty_label="Select a Unit",
        widget=forms.Select(attrs={'class': 'form-select block w-full mt-1'})
    )
    day_type = forms.ModelChoiceField(
        queryset=DayType.objects.all(),
        empty_label="Select Day Type",
        widget=forms.Select(attrs={'class': 'form-select block w-full mt-1'})
    )
    morning_price = forms.DecimalField(
        max_digits=10, decimal_places=2, min_value=0,
        widget=forms.NumberInput(attrs={'class': 'form-input block w-full mt-1', 'placeholder': 'Price for 06:00-12:00'})
    )
    afternoon_price = forms.DecimalField(
        max_digits=10, decimal_places=2, min_value=0,
        widget=forms.NumberInput(attrs={'class': 'form-input block w-full mt-1', 'placeholder': 'Price for 12:00-18:00'})
    )
    night_price = forms.DecimalField(
        max_digits=10, decimal_places=2, min_value=0,
        widget=forms.NumberInput(attrs={'class': 'form-input block w-full mt-1', 'placeholder': 'Price for 18:00-06:00'})
    )

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user and hasattr(user, 'profile') and user.profile.role == 'owner':
            self.fields['turf'].queryset = Turf.objects.filter(owner=user)
        
        if 'turf' in self.data:
            try:
                turf_id = int(self.data.get('turf'))
                self.fields['unit'].queryset = TurfUnit.objects.filter(turf_id=turf_id).order_by('name')
            except (ValueError, TypeError):
                pass # Invalid turf_id, leave units empty

    def save(self):
        """Save pricing entries for all time categories"""
        from .models import Session
        
        # Get or create sessions
        morning_session, _ = Session.objects.get_or_create(
            name='morning',
            defaults={'start_time': '06:00', 'end_time': '12:00', 'is_active': True}
        )
        afternoon_session, _ = Session.objects.get_or_create(
            name='afternoon', 
            defaults={'start_time': '12:00', 'end_time': '18:00', 'is_active': True}
        )
        night_session, _ = Session.objects.get_or_create(
            name='night',
            defaults={'start_time': '18:00', 'end_time': '06:00', 'is_active': True}
        )
        
        unit = self.cleaned_data['unit']
        day_type = self.cleaned_data['day_type']
        
        created_entries = []
        
        # Create/update pricing entries for each time category
        pricing_data = [
            (morning_session, self.cleaned_data['morning_price']),
            (afternoon_session, self.cleaned_data['afternoon_price']),
            (night_session, self.cleaned_data['night_price']),
        ]
        
        for session, price in pricing_data:
            pricing_entry, created = PricingMatrix.objects.update_or_create(
                unit=unit,
                session=session,
                day_type=day_type,
                defaults={'price': price, 'is_active': True}
            )
            created_entries.append(pricing_entry)
        
        # Update existing available slots with new pricing
        try:
            from booking.views import update_slots_with_pricing
            updated_slots_count = update_slots_with_pricing(unit, created_entries)
            print(f"DEBUG: Updated {updated_slots_count} slots for unit {unit.name}")
        except Exception as e:
            print(f"DEBUG: Error updating slots: {e}")
        
        return created_entries


class PricingEditForm(forms.ModelForm):
    """Form for editing individual pricing entries"""
    class Meta:
        model = PricingMatrix
        fields = ['price']
        widgets = {
            'price': forms.NumberInput(attrs={'class': 'form-input block w-full mt-1'})
        }
from django import forms
from django.core.exceptions import ValidationError
from .models import PromoCode, PromotionCategory
from .services import PromoCodeService


class PromoCodeValidationForm(forms.Form):
    """Form for validating promo codes"""
    promo_code = forms.CharField(
        max_length=50,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent',
            'placeholder': 'Enter promo code',
            'style': 'text-transform: uppercase;'
        }),
        help_text='Enter your promo code'
    )
    
    def clean_promo_code(self):
        code = self.cleaned_data.get('promo_code', '').strip().upper()
        if not code:
            raise ValidationError('Promo code is required')
        return code


class PromoCodeForm(forms.ModelForm):
    """Form for creating/editing promo codes"""
    
    class Meta:
        model = PromoCode
        fields = [
            'code', 'title', 'description', 'category', 'discount_type', 
            'discount_value', 'max_discount', 'max_uses', 'max_uses_per_user',
            'min_booking_amount', 'start_date', 'end_date', 'is_active',
            'status', 'applicable_turfs', 'applicable_sport_categories',
            'admin_notes'
        ]
        widgets = {
            'code': forms.TextInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'style': 'text-transform: uppercase;'
            }),
            'title': forms.TextInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent'
            }),
            'description': forms.Textarea(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'rows': 3
            }),
            'discount_value': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'step': '0.01',
                'min': '0'
            }),
            'max_discount': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'step': '0.01',
                'min': '0'
            }),
            'min_booking_amount': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'step': '0.01',
                'min': '0'
            }),
            'max_uses': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'min': '1'
            }),
            'max_uses_per_user': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'min': '1'
            }),
            'start_date': forms.DateTimeInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'type': 'datetime-local'
            }),
            'end_date': forms.DateTimeInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'type': 'datetime-local'
            }),
            'admin_notes': forms.Textarea(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'rows': 3
            }),
            'applicable_turfs': forms.CheckboxSelectMultiple(attrs={
                'class': 'space-y-2'
            }),
            'applicable_sport_categories': forms.CheckboxSelectMultiple(attrs={
                'class': 'space-y-2'
            }),
        }
    
    def clean_code(self):
        code = self.cleaned_data.get('code', '').strip().upper()
        if not code:
            raise ValidationError('Promo code is required')
        return code
    
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        discount_type = cleaned_data.get('discount_type')
        discount_value = cleaned_data.get('discount_value')
        max_discount = cleaned_data.get('max_discount')
        
        # Validate date range
        if start_date and end_date and start_date >= end_date:
            raise ValidationError('End date must be after start date')
        
        # Validate discount values
        if discount_type == 'percentage' and discount_value and discount_value > 100:
            raise ValidationError('Percentage discount cannot exceed 100%')
        
        if discount_type == 'percentage' and max_discount and discount_value:
            # This is handled in the model's calculate_discount method
            pass
        
        return cleaned_data


class PromotionCategoryForm(forms.ModelForm):
    """Form for creating/editing promotion categories"""
    
    class Meta:
        model = PromotionCategory
        fields = ['name', 'description', 'color', 'icon', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent'
            }),
            'description': forms.Textarea(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'rows': 3
            }),
            'color': forms.TextInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'type': 'color'
            }),
            'icon': forms.TextInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'placeholder': '🏷️'
            }),
        }
from django import forms
from .models import Turf, TurfUnit


class TurfUnitForm(forms.ModelForm):
    """Form for creating and editing turf units"""
    
    class Meta:
        model = TurfUnit
        fields = ['name', 'description', 'image', 'order', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'placeholder': 'Enter unit name (e.g., Court 1, Field A)'
            }),
            'description': forms.Textarea(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'placeholder': 'Enter unit description',
                'rows': 4
            }),
            'image': forms.FileInput(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'accept': 'image/*'
            }),
            'order': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent',
                'min': '0',
                'placeholder': 'Display order (0 = first)'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500'
            })
        }
    
    def __init__(self, turf=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.turf = turf
        
        # Set default order if creating new unit
        if not self.instance.pk and turf:
            last_unit = TurfUnit.objects.filter(turf=turf).order_by('-order').first()
            if last_unit:
                self.fields['order'].initial = last_unit.order + 1
            else:
                self.fields['order'].initial = 1
    
    def clean_name(self):
        name = self.cleaned_data.get('name')
        if name and self.turf:
            # Check for duplicate names within the same turf
            queryset = TurfUnit.objects.filter(turf=self.turf, name=name)
            if self.instance.pk:
                queryset = queryset.exclude(pk=self.instance.pk)
            
            if queryset.exists():
                raise forms.ValidationError(f"A unit with the name '{name}' already exists in this turf.")
        
        return name


class TurfUnitBulkForm(forms.Form):
    """Form for bulk creating multiple units for a turf"""
    
    turf = forms.ModelChoiceField(
        queryset=Turf.objects.none(),
        empty_label="Select a turf...",
        widget=forms.Select(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent',
            'id': 'id_turf'
        })
    )
    
    unit_count = forms.IntegerField(
        min_value=1,
        max_value=20,
        initial=1,
        widget=forms.NumberInput(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent',
            'min': '1',
            'max': '20'
        })
    )
    
    unit_prefix = forms.CharField(
        max_length=50,
        initial="Court",
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent',
            'placeholder': 'Unit prefix (e.g., Court, Field, Hall)'
        })
    )
    
    def __init__(self, user=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Filter turfs by owner if user is provided
        if user and hasattr(user, 'profile') and user.profile.role == 'owner':
            self.fields['turf'].queryset = Turf.objects.filter(owner=user)
        else:
            self.fields['turf'].queryset = Turf.objects.all()
    
    def save(self):
        """Create multiple units for the selected turf"""
        turf = self.cleaned_data['turf']
        unit_count = self.cleaned_data['unit_count']
        unit_prefix = self.cleaned_data['unit_prefix']
        
        created_units = []
        
        # Get the last order number for this turf
        last_unit = TurfUnit.objects.filter(turf=turf).order_by('-order').first()
        start_order = (last_unit.order + 1) if last_unit else 1
        
        for i in range(unit_count):
            unit_name = f"{unit_prefix} {i + 1}"
            
            # Check if unit already exists
            if not TurfUnit.objects.filter(turf=turf, name=unit_name).exists():
                unit = TurfUnit.objects.create(
                    turf=turf,
                    name=unit_name,
                    description=f"{unit_name} at {turf.name}",
                    order=start_order + i,
                    is_active=True
                )
                created_units.append(unit)
        
        return created_units

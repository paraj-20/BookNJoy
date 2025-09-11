from django import forms
from django.core.exceptions import ValidationError
from .models import CustomerSupport


class ContactForm(forms.ModelForm):
    """Contact form for customer support inquiries"""
    
    class Meta:
        model = CustomerSupport
        fields = ['name', 'email', 'phone', 'subject', 'message', 'category']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Your full name',
                'required': True
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'your.email@example.com',
                'required': True
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '+91 98765 43210 (optional)'
            }),
            'subject': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Brief subject of your inquiry',
                'required': True
            }),
            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Please describe your inquiry in detail...',
                'rows': 6,
                'required': True
            }),
            'category': forms.Select(attrs={
                'class': 'form-select',
                'required': True
            })
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set default category
        self.fields['category'].initial = CustomerSupport.CATEGORY_GENERAL
        # Make phone optional
        self.fields['phone'].required = False
    
    def clean_name(self):
        name = self.cleaned_data.get('name')
        if name and len(name.strip()) < 2:
            raise ValidationError("Name must be at least 2 characters long.")
        return name.strip()
    
    def clean_subject(self):
        subject = self.cleaned_data.get('subject')
        if subject and len(subject.strip()) < 5:
            raise ValidationError("Subject must be at least 5 characters long.")
        return subject.strip()
    
    def clean_message(self):
        message = self.cleaned_data.get('message')
        if message and len(message.strip()) < 10:
            raise ValidationError("Message must be at least 10 characters long.")
        return message.strip()
    
    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if phone:
            # Remove all non-digit characters
            phone_digits = ''.join(filter(str.isdigit, phone))
            if len(phone_digits) < 10:
                raise ValidationError("Phone number must have at least 10 digits.")
        return phone


class SupportTicketForm(forms.ModelForm):
    """Form for admin to manage support tickets"""
    
    class Meta:
        model = CustomerSupport
        fields = ['status', 'priority', 'assigned_to', 'admin_response', 'resolution_notes']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'assigned_to': forms.Select(attrs={'class': 'form-select'}),
            'admin_response': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Your response to the customer...'
            }),
            'resolution_notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Internal notes about resolution...'
            })
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only show staff users in assigned_to field
        from django.contrib.auth.models import User
        self.fields['assigned_to'].queryset = User.objects.filter(is_staff=True)


class SupportFilterForm(forms.Form):
    """Form for filtering support tickets"""
    
    STATUS_CHOICES = [('', 'All Status')] + list(CustomerSupport.STATUS_CHOICES)
    PRIORITY_CHOICES = [('', 'All Priority')] + list(CustomerSupport.PRIORITY_CHOICES)
    CATEGORY_CHOICES = [('', 'All Categories')] + list(CustomerSupport.CATEGORY_CHOICES)
    
    status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    priority = forms.ChoiceField(
        choices=PRIORITY_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    category = forms.ChoiceField(
        choices=CATEGORY_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    assigned_to = forms.ModelChoiceField(
        queryset=None,
        required=False,
        empty_label="All Assignees",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search tickets...'
        })
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from django.contrib.auth.models import User
        self.fields['assigned_to'].queryset = User.objects.filter(is_staff=True)

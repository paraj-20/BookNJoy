# booking/forms_reviews.py
from django import forms
from django.core.exceptions import ValidationError
from .models import TurfReview, Turf, Booking


class TurfReviewForm(forms.ModelForm):
    """Form for submitting turf reviews"""
    
    class Meta:
        model = TurfReview
        fields = [
            'rating', 'comment', 
            'facility_rating', 'cleanliness_rating', 
            'staff_rating', 'value_rating'
        ]
        widgets = {
            'rating': forms.Select(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white text-gray-900',
                'required': True
            }),
            'comment': forms.Textarea(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white text-gray-900 resize-none',
                'rows': 5,
                'placeholder': 'Share your experience with this turf...',
                'required': True
            }),
            'facility_rating': forms.Select(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white text-gray-900'
            }),
            'cleanliness_rating': forms.Select(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white text-gray-900'
            }),
            'staff_rating': forms.Select(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white text-gray-900'
            }),
            'value_rating': forms.Select(attrs={
                'class': 'w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white text-gray-900'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        self.turf = kwargs.pop('turf', None)
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Make detailed ratings optional
        for field in ['facility_rating', 'cleanliness_rating', 'staff_rating', 'value_rating']:
            self.fields[field].required = False
            self.fields[field].choices = [('', 'Select rating (optional)')] + list(self.fields[field].choices)[1:]
    
    def clean(self):
        cleaned_data = super().clean()
        
        # Validate that user can review this turf
        if self.turf and self.user:
            if not self.turf.can_user_review(self.user):
                raise ValidationError("You can only review turfs you have booked and used.")
        
        # Validate that overall rating is provided
        if not cleaned_data.get('rating'):
            raise ValidationError("Please provide an overall rating.")
        
        # Validate comment length
        comment = cleaned_data.get('comment', '')
        if len(comment.strip()) < 10:
            raise ValidationError("Please provide a more detailed comment (at least 10 characters).")
        
        return cleaned_data


class ReviewSearchForm(forms.Form):
    """Form for filtering and searching reviews"""
    
    RATING_FILTER_CHOICES = [
        ('', 'All Ratings'),
        ('5', '5 Stars'),
        ('4', '4 Stars'),
        ('3', '3 Stars'),
        ('2', '2 Stars'),
        ('1', '1 Star'),
    ]
    
    SORT_CHOICES = [
        ('newest', 'Newest First'),
        ('oldest', 'Oldest First'),
        ('highest', 'Highest Rating'),
        ('lowest', 'Lowest Rating'),
        ('most_helpful', 'Most Helpful'),
    ]
    
    rating_filter = forms.ChoiceField(
        choices=RATING_FILTER_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    sort_by = forms.ChoiceField(
        choices=SORT_CHOICES,
        required=False,
        initial='newest',
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    search_query = forms.CharField(
        required=False,
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search reviews...'
        })
    )


class ReviewResponseForm(forms.Form):
    """Form for turf owners to respond to reviews"""
    
    response = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Respond to this review...'
        }),
        max_length=500,
        help_text="Maximum 500 characters"
    )
    
    def clean_response(self):
        response = self.cleaned_data.get('response', '')
        if len(response.strip()) < 10:
            raise ValidationError("Response must be at least 10 characters long.")
        return response

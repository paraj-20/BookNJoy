# tournaments/forms.py
from django import forms
from .models import Tournament, TournamentUnit

class TournamentForm(forms.ModelForm):
    class Meta:
        model = Tournament
        fields = ['title', 'turf', 'unit', 'start_date', 'end_date', 'entry_fee', 'team_size_min', 'team_size_max', 'bracket_type', 'description']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 4}),
        }

class TournamentUnitForm(forms.ModelForm):
    class Meta:
        model = TournamentUnit
        fields = ['turf', 'name', 'description', 'price_per_hour', 'is_active']

class TournamentRegistrationForm(forms.Form):
    team_name = forms.CharField(
        max_length=120,
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter your team name'
        }),
        label='Team Name'
    )
    
    captain_name = forms.CharField(
        max_length=120,
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter captain name'
        }),
        label='Captain Name'
    )
    
    captain_phone = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter captain phone number'
        }),
        label='Captain Phone'
    )
    
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter email address (optional)'
        }),
        label='Email'
    )
    
    player_1_name = forms.CharField(
        max_length=120,
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter player name'
        }),
        label='Player 1 Name'
    )
    
    player_1_phone = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
            'placeholder': 'Enter player phone number'
        }),
        label='Player 1 Phone'
    )
    
    agree_rules = forms.BooleanField(
        required=True,
        widget=forms.CheckboxInput(attrs={
            'class': 'h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded'
        }),
        label='I agree to the tournament rules and terms of participation'
    )
    
    agree_fee = forms.BooleanField(
        required=True,
        widget=forms.CheckboxInput(attrs={
            'class': 'h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded'
        }),
        label='I understand the entry fee will be charged'
    )
    
    def __init__(self, *args, **kwargs):
        self.tournament = kwargs.pop('tournament', None)
        super().__init__(*args, **kwargs)
        
        if self.tournament:
            # Add dynamic player fields based on tournament team size
            for i in range(2, self.tournament.team_size_max + 1):
                self.fields[f'player_{i}_name'] = forms.CharField(
                    max_length=120,
                    required=False,
                    widget=forms.TextInput(attrs={
                        'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
                        'placeholder': f'Enter player {i} name (optional)'
                    }),
                    label=f'Player {i} Name (Optional)'
                )
                self.fields[f'player_{i}_phone'] = forms.CharField(
                    max_length=20,
                    required=False,
                    widget=forms.TextInput(attrs={
                        'class': 'w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200',
                        'placeholder': f'Enter player {i} phone (optional)'
                    }),
                    label=f'Player {i} Phone (Optional)'
                )
    
    def clean(self):
        cleaned_data = super().clean()
        
        # Check minimum team size
        if self.tournament:
            min_players = self.tournament.team_size_min
            player_count = 0
            
            # Count players with names
            for i in range(1, self.tournament.team_size_max + 1):
                name_field = f'player_{i}_name'
                if name_field in cleaned_data and cleaned_data[name_field]:
                    player_count += 1
            
            if player_count < min_players:
                raise forms.ValidationError(f'You must have at least {min_players} players in your team.')
        
        # Validate email if provided
        email = cleaned_data.get('email')
        if email:
            from django.core.validators import validate_email
            try:
                validate_email(email)
            except forms.ValidationError:
                raise forms.ValidationError('Please enter a valid email address.')
        
        return cleaned_data 

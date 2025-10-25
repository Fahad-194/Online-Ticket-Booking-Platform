from django import forms
from django.contrib.auth.models import User
from .models import TravelExperience
from Main.models import CustomUser
from .models import UserProfile

class MultiFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True

class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ['username', 'email','phone_number']

class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['profile_picture', 'full_name', 'address', 'phone_number', 'profession', 'journey_choice', 'bio']

class TravelExperienceForm(forms.ModelForm):
    photos = forms.FileField(
        widget=MultiFileInput(attrs={'multiple': True, 'accept': 'image/*'}),
        required=False,
        label='Photos'
    )
    videos = forms.FileField(
        widget=MultiFileInput(attrs={'multiple': True, 'accept': 'video/*'}),
        required=False,
        label='Videos'
    )
    
    class Meta:
        model = TravelExperience
        fields = ['title', 'description']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Amazing Trip to Cox\'s Bazar'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Share your story, tips, and memorable moments...',
                'rows': 5
            })
        }


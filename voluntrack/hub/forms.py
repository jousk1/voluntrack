from django import forms
from .models import Contribution, Event

class ContributionForm(forms.ModelForm):
    class Meta:
        model = Contribution
        fields = ["event", "department", "date", "hours", "description"]

class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ["title", "description", "department", "date", "location", "capacity"]

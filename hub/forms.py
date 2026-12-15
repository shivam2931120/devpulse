from django import forms

from .models import Team


class TopicsForm(forms.ModelForm):
    class Meta:
        model = Team
        fields = ["topics"]
        widgets = {"topics": forms.CheckboxSelectMultiple}

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.utils import timezone

from .models import Auteur, Categorie, Livre


class InscriptionForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email")


class AuteurForm(forms.ModelForm):
    class Meta:
        model = Auteur
        fields = ("nom", "pays", "biographie")


class CategorieForm(forms.ModelForm):
    class Meta:
        model = Categorie
        fields = ("nom", "slug", "description")


class LivreForm(forms.ModelForm):
    class Meta:
        model = Livre
        fields = (
            "titre",
            "isbn",
            "annee_publication",
            "auteur",
            "categories",
            "exemplaires_total",
            "exemplaires_disponibles",
        )
        widgets = {
            "categories": forms.CheckboxSelectMultiple(),
        }

    def clean(self):
        cleaned = super().clean()
        total = cleaned.get("exemplaires_total")
        dispo = cleaned.get("exemplaires_disponibles")
        if total is not None and dispo is not None and dispo > total:
            self.add_error(
                "exemplaires_disponibles",
                "Les exemplaires disponibles ne peuvent pas dépasser le total.",
            )
        return cleaned


class EmpruntDemandeForm(forms.Form):
    date_retour_prevue = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date"}),
        label="Date de retour prévue",
    )

    def clean_date_retour_prevue(self):
        date_retour = self.cleaned_data["date_retour_prevue"]
        if date_retour <= timezone.localdate():
            raise forms.ValidationError("Choisissez une date future.")
        return date_retour
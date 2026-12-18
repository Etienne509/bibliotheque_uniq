from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Auteur(models.Model):
    """Représente l'auteur d'un ou plusieurs ouvrages de la bibliothèque."""

    nom = models.CharField(max_length=150)
    pays = models.CharField(max_length=100, blank=True)
    biographie = models.TextField(blank=True)

    class Meta:
        ordering = ["nom"]

    def __str__(self):
        return self.nom


class Categorie(models.Model):
    """Représente une catégorie thématique (ex. Roman, Sciences, Informatique)."""

    nom = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["nom"]

    def __str__(self):
        return self.nom


class Livre(models.Model):
    """Représente un ouvrage catalogué et le suivi de ses exemplaires."""

    titre = models.CharField(max_length=200)
    isbn = models.CharField(max_length=20, unique=True)
    annee_publication = models.PositiveIntegerField()
    exemplaires_total = models.PositiveIntegerField(default=1)
    exemplaires_disponibles = models.PositiveIntegerField(default=1)
    auteur = models.ForeignKey(
        Auteur,
        on_delete=models.CASCADE,
        related_name="livres",
    )
    categories = models.ManyToManyField(
        Categorie,
        related_name="livres",
        blank=True,
    )

    class Meta:
        ordering = ["titre"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(exemplaires_disponibles__lte=models.F("exemplaires_total")),
                name="disponibles_lte_total",
            ),
        ]

    def clean(self):
        super().clean()
        if self.exemplaires_disponibles > self.exemplaires_total:
            raise ValidationError(
                "Le nombre d'exemplaires disponibles ne peut pas dépasser le total."
            )

    def __str__(self):
        return f"{self.titre} ({self.annee_publication})"


class Emprunt(models.Model):
    """Représente l'emprunt et le retour d'un livre par un utilisateur."""

    class Statut(models.TextChoices):
        EN_COURS = "EN_COURS", "En cours"
        RETOURNE = "RETOURNE", "Retourné"

    livre = models.ForeignKey(
        Livre,
        on_delete=models.PROTECT,
        related_name="emprunts",
    )
    emprunteur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="emprunts",
    )
    date_emprunt = models.DateField(default=timezone.localdate)
    date_retour_prevue = models.DateField()
    date_retour_effective = models.DateField(null=True, blank=True)
    statut = models.CharField(
        max_length=15,
        choices=Statut.choices,
        default=Statut.EN_COURS,
    )

    class Meta:
        ordering = ["-date_emprunt", "-id"]

    def clean(self):
        super().clean()
        if self.date_retour_prevue and self.date_emprunt:
            if self.date_retour_prevue < self.date_emprunt:
                raise ValidationError(
                    "La date de retour prévue ne peut pas être antérieure à la date d'emprunt."
                )

    def __str__(self):
        return f"{self.livre.titre} — {self.emprunteur} ({self.get_statut_display()})"
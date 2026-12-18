from django.contrib import admin

from .models import Auteur, Categorie, Emprunt, Livre


@admin.register(Auteur)
class AuteurAdmin(admin.ModelAdmin):
    list_display = ("nom", "pays")
    search_fields = ("nom", "pays")
    list_filter = ("pays",)


@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display = ("nom", "slug")
    search_fields = ("nom", "slug")
    prepopulated_fields = {"slug": ("nom",)}


@admin.register(Livre)
class LivreAdmin(admin.ModelAdmin):
    list_display = (
        "titre",
        "auteur",
        "isbn",
        "annee_publication",
        "exemplaires_disponibles",
        "exemplaires_total",
    )
    list_filter = ("annee_publication", "categories", "auteur")
    search_fields = ("titre", "isbn", "auteur__nom")
    filter_horizontal = ("categories",)


@admin.register(Emprunt)
class EmpruntAdmin(admin.ModelAdmin):
    list_display = (
        "livre",
        "emprunteur",
        "statut",
        "date_emprunt",
        "date_retour_prevue",
        "date_retour_effective",
    )
    list_filter = ("statut", "date_emprunt", "date_retour_prevue")
    search_fields = ("livre__titre", "emprunteur__username", "emprunteur__email")
    date_hierarchy = "date_emprunt"
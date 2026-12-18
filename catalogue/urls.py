from django.urls import path

from . import views

app_name = "catalogue"

urlpatterns = [
    path("", views.liste_livres, name="liste_livres"),
    path("inscription/", views.inscription, name="inscription"),
    path("livres/<int:pk>/", views.detail_livre, name="detail_livre"),
    path("livres/nouveau/", views.livre_creer, name="livre_creer"),
    path("livres/<int:pk>/modifier/", views.livre_modifier, name="livre_modifier"),
    path("livres/<int:pk>/supprimer/", views.livre_supprimer, name="livre_supprimer"),
    path("livres/<int:pk>/emprunter/", views.emprunter_view, name="emprunter"),
    path("auteurs/nouveau/", views.auteur_creer, name="auteur_creer"),
    path("categories/", views.liste_categories, name="liste_categories"),
    path("categories/nouvelle/", views.categorie_creer, name="categorie_creer"),
    path("categories/<int:pk>/modifier/", views.categorie_modifier, name="categorie_modifier"),
    path("categories/<int:pk>/supprimer/", views.categorie_supprimer, name="categorie_supprimer"),
    path("emprunts/", views.mes_emprunts, name="mes_emprunts"),
    path("emprunts/<int:emprunt_id>/retourner/", views.retourner_view, name="retourner"),
]
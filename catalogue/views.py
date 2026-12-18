from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import AuteurForm, CategorieForm, EmpruntDemandeForm, InscriptionForm, LivreForm
from .models import Auteur, Categorie, Emprunt, Livre
from .services import (
    RegleMetierError,
    emprunter_livre,
    est_bibliothecaire,
    retourner_livre,
)


def _exiger_bibliothecaire(request):
    if not request.user.is_authenticated:
        raise PermissionDenied("Authentification requise.")
    if not est_bibliothecaire(request.user):
        raise PermissionDenied("Accès réservé aux bibliothécaires.")


def inscription(request):
    if request.user.is_authenticated:
        return redirect("catalogue:liste_livres")

    if request.method == "POST":
        form = InscriptionForm(request.POST)
        if form.is_valid():
            user = form.save()
            lecteur_group, _ = Group.objects.get_or_create(name="lecteur")
            user.groups.add(lecteur_group)
            login(request, user)
            messages.success(request, "Compte créé avec succès. Bienvenue sur bibliothèque uniQ.")
            return redirect("catalogue:liste_livres")
        messages.error(request, "Veuillez corriger les erreurs du formulaire.")
    else:
        form = InscriptionForm()

    return render(request, "registration/inscription.html", {"form": form})


def liste_livres(request):
    queryset = Livre.objects.select_related("auteur").prefetch_related("categories").order_by("titre")

    q = request.GET.get("q", "").strip()
    cat_slug = request.GET.get("categorie", "").strip()
    dispo_only = request.GET.get("disponible") == "1"

    if q:
        queryset = queryset.filter(
            Q(titre__icontains=q)
            | Q(isbn__icontains=q)
            | Q(auteur__nom__icontains=q)
        )
    if cat_slug:
        queryset = queryset.filter(categories__slug=cat_slug)
    if dispo_only:
        queryset = queryset.filter(exemplaires_disponibles__gt=0)

    paginator = Paginator(queryset.distinct(), 6)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "page_obj": page_obj,
        "categories": Categorie.objects.all(),
        "q": q,
        "cat_slug": cat_slug,
        "dispo_only": dispo_only,
        "est_biblio": est_bibliothecaire(request.user),
    }
    return render(request, "catalogue/liste_livres.html", context)


def detail_livre(request, pk):
    livre = get_object_or_404(
        Livre.objects.select_related("auteur").prefetch_related("categories"),
        pk=pk,
    )
    default_date = timezone.localdate() + timedelta(days=14)
    form = EmpruntDemandeForm(initial={"date_retour_prevue": default_date})

    emprunt_actif = None
    if request.user.is_authenticated:
        emprunt_actif = Emprunt.objects.filter(
            livre=livre,
            emprunteur=request.user,
            statut=Emprunt.Statut.EN_COURS,
        ).first()

    return render(
        request,
        "catalogue/detail_livre.html",
        {
            "livre": livre,
            "form": form,
            "emprunt_actif": emprunt_actif,
            "est_biblio": est_bibliothecaire(request.user),
        },
    )


@login_required
def livre_creer(request):
    _exiger_bibliothecaire(request)
    if request.method == "POST":
        form = LivreForm(request.POST)
        if form.is_valid():
            livre = form.save()
            messages.success(request, f"L'ouvrage « {livre.titre} » a été ajouté.")
            return redirect("catalogue:detail_livre", pk=livre.pk)
        messages.error(request, "Veuillez corriger les erreurs du formulaire.")
    else:
        form = LivreForm()
    return render(request, "catalogue/livre_form.html", {"form": form, "titre_action": "Ajouter un ouvrage"})


@login_required
def livre_modifier(request, pk):
    _exiger_bibliothecaire(request)
    livre = get_object_or_404(Livre, pk=pk)
    if request.method == "POST":
        form = LivreForm(request.POST, instance=livre)
        if form.is_valid():
            livre = form.save()
            messages.success(request, f"L'ouvrage « {livre.titre} » a été mis à jour.")
            return redirect("catalogue:detail_livre", pk=livre.pk)
        messages.error(request, "Veuillez corriger les erreurs du formulaire.")
    else:
        form = LivreForm(instance=livre)
    return render(request, "catalogue/livre_form.html", {"form": form, "titre_action": "Modifier l'ouvrage"})


@login_required
@require_POST
def livre_supprimer(request, pk):
    _exiger_bibliothecaire(request)
    livre = get_object_or_404(Livre, pk=pk)
    titre = livre.titre
    try:
        livre.delete()
        messages.success(request, f"L'ouvrage « {titre} » a été supprimé.")
    except Exception:
        messages.error(
            request,
            "Impossible de supprimer cet ouvrage : des emprunts y sont rattachés.",
        )
        return redirect("catalogue:detail_livre", pk=livre.pk)
    return redirect("catalogue:liste_livres")


@login_required
def liste_categories(request):
    _exiger_bibliothecaire(request)
    categories = Categorie.objects.all()
    return render(request, "catalogue/liste_categories.html", {"categories": categories})


@login_required
def categorie_creer(request):
    _exiger_bibliothecaire(request)
    if request.method == "POST":
        form = CategorieForm(request.POST)
        if form.is_valid():
            cat = form.save()
            messages.success(request, f"Catégorie « {cat.nom} » créée.")
            return redirect("catalogue:liste_categories")
        messages.error(request, "Erreur de validation.")
    else:
        form = CategorieForm()
    return render(request, "catalogue/categorie_form.html", {"form": form, "titre_action": "Nouvelle catégorie"})


@login_required
def categorie_modifier(request, pk):
    _exiger_bibliothecaire(request)
    cat = get_object_or_404(Categorie, pk=pk)
    if request.method == "POST":
        form = CategorieForm(request.POST, instance=cat)
        if form.is_valid():
            form.save()
            messages.success(request, f"Catégorie « {cat.nom} » modifiée.")
            return redirect("catalogue:liste_categories")
        messages.error(request, "Erreur de validation.")
    else:
        form = CategorieForm(instance=cat)
    return render(request, "catalogue/categorie_form.html", {"form": form, "titre_action": "Modifier la catégorie"})


@login_required
@require_POST
def categorie_supprimer(request, pk):
    _exiger_bibliothecaire(request)
    cat = get_object_or_404(Categorie, pk=pk)
    nom = cat.nom
    cat.delete()
    messages.success(request, f"Catégorie « {nom} » supprimée.")
    return redirect("catalogue:liste_categories")


@login_required
def auteur_creer(request):
    _exiger_bibliothecaire(request)
    if request.method == "POST":
        form = AuteurForm(request.POST)
        if form.is_valid():
            auteur = form.save()
            messages.success(request, f"Auteur « {auteur.nom} » ajouté.")
            return redirect("catalogue:livre_creer")
        messages.error(request, "Erreur de validation.")
    else:
        form = AuteurForm()
    return render(request, "catalogue/auteur_form.html", {"form": form})


@login_required
@require_POST
def emprunter_view(request, pk):
    form = EmpruntDemandeForm(request.POST)
    date_prevue = None
    if form.is_valid():
        date_prevue = form.cleaned_data["date_retour_prevue"]

    try:
        emprunt = emprunter_livre(
            utilisateur=request.user,
            livre_id=pk,
            date_retour_prevue=date_prevue,
        )
        messages.success(
            request,
            f"Emprunt confirmé pour « {emprunt.livre.titre} » (retour prévu le {emprunt.date_retour_prevue}).",
        )
    except RegleMetierError as exc:
        messages.error(request, str(exc))

    return redirect("catalogue:detail_livre", pk=pk)


@login_required
@require_POST
def retourner_view(request, emprunt_id):
    try:
        emprunt, en_retard = retourner_livre(emprunt_id=emprunt_id, utilisateur=request.user)
        if en_retard:
            messages.warning(
                request,
                f"Ouvrage « {emprunt.livre.titre} » retourné en retard.",
            )
        else:
            messages.success(
                request,
                f"Ouvrage « {emprunt.livre.titre} » retourné dans les délais.",
            )
    except PermissionError as exc:
        raise PermissionDenied(str(exc))
    except RegleMetierError as exc:
        messages.error(request, str(exc))

    return redirect("catalogue:mes_emprunts")


@login_required
def mes_emprunts(request):
    if est_bibliothecaire(request.user):
        emprunts = Emprunt.objects.select_related("livre", "emprunteur").all()
    else:
        emprunts = Emprunt.objects.select_related("livre", "emprunteur").filter(emprunteur=request.user)

    today = timezone.localdate()
    return render(
        request,
        "catalogue/mes_emprunts.html",
        {
            "emprunts": emprunts,
            "today": today,
            "est_biblio": est_bibliothecaire(request.user),
        },
    )
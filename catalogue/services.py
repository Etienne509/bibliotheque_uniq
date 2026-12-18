from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from .models import Emprunt, Livre

MAX_EMPRUNTS_ACTIFS = 3
DUREE_EMPRUNT_JOURS = 14


class RegleMetierError(Exception):
    """Erreur métier levée lorsqu'une contrainte de prêt ou de retour est violée."""


def est_bibliothecaire(user):
    return user.is_authenticated and (
        user.is_superuser or user.groups.filter(name="bibliothecaire").exists()
    )


def emprunter_livre(*, utilisateur, livre_id, date_retour_prevue=None):
    """Enregistre un emprunt de manière atomique en vérifiant les règles métier."""
    today = timezone.localdate()
    if date_retour_prevue is None:
        date_retour_prevue = today + timedelta(days=DUREE_EMPRUNT_JOURS)

    if date_retour_prevue <= today:
        raise RegleMetierError("La date de retour prévue doit être postérieure à aujourd'hui.")

    with transaction.atomic():
        livre = Livre.objects.select_for_update().filter(pk=livre_id).first()
        if livre is None:
            raise RegleMetierError("Ouvrage introuvable.")

        if livre.exemplaires_disponibles <= 0:
            raise RegleMetierError("Aucun exemplaire disponible pour cet ouvrage.")

        actifs_utilisateur = Emprunt.objects.filter(
            emprunteur=utilisateur,
            statut=Emprunt.Statut.EN_COURS,
        ).count()
        if actifs_utilisateur >= MAX_EMPRUNTS_ACTIFS:
            raise RegleMetierError(
                f"Limite atteinte : maximum {MAX_EMPRUNTS_ACTIFS} emprunts actifs simultanés."
            )

        deja_emprunte = Emprunt.objects.filter(
            livre=livre,
            emprunteur=utilisateur,
            statut=Emprunt.Statut.EN_COURS,
        ).exists()
        if deja_emprunte:
            raise RegleMetierError("Vous avez déjà un emprunt en cours pour cet ouvrage.")

        livre.exemplaires_disponibles -= 1
        livre.save(update_fields=["exemplaires_disponibles"])

        emprunt = Emprunt.objects.create(
            livre=livre,
            emprunteur=utilisateur,
            date_emprunt=today,
            date_retour_prevue=date_retour_prevue,
            statut=Emprunt.Statut.EN_COURS,
        )
        return emprunt


def retourner_livre(*, emprunt_id, utilisateur):
    """Marque un emprunt comme retourné et restaure le stock sans dépasser le total."""
    today = timezone.localdate()

    with transaction.atomic():
        emprunt = (
            Emprunt.objects.select_for_update()
            .select_related("livre", "emprunteur")
            .filter(pk=emprunt_id)
            .first()
        )
        if emprunt is None:
            raise RegleMetierError("Emprunt introuvable.")

        if emprunt.emprunteur_id != utilisateur.id and not est_bibliothecaire(utilisateur):
            raise PermissionError("Vous ne pouvez pas retourner l'emprunt d'un autre utilisateur.")

        if emprunt.statut == Emprunt.Statut.RETOURNE:
            raise RegleMetierError("Cet emprunt a déjà été retourné.")

        en_retard = today > emprunt.date_retour_prevue
        emprunt.statut = Emprunt.Statut.RETOURNE
        emprunt.date_retour_effective = today
        emprunt.save(update_fields=["statut", "date_retour_effective"])

        livre = Livre.objects.select_for_update().get(pk=emprunt.livre_id)
        if livre.exemplaires_disponibles < livre.exemplaires_total:
            livre.exemplaires_disponibles += 1
            livre.save(update_fields=["exemplaires_disponibles"])

        return emprunt, en_retard
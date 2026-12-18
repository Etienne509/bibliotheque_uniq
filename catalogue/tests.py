from datetime import timedelta

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Auteur, Categorie, Emprunt, Livre
from .services import RegleMetierError, emprunter_livre, retourner_livre


class BibliothequeTests(TestCase):
    def setUp(self):
        self.grp_lecteur = Group.objects.create(name="lecteur")
        self.grp_biblio = Group.objects.create(name="bibliothecaire")

        self.lecteur1 = User.objects.create_user(username="u1", password="Password123!")
        self.lecteur1.groups.add(self.grp_lecteur)

        self.lecteur2 = User.objects.create_user(username="u2", password="Password123!")
        self.lecteur2.groups.add(self.grp_lecteur)

        self.biblio = User.objects.create_user(
            username="biblio", password="Password123!", is_staff=True
        )
        self.biblio.groups.add(self.grp_biblio)

        self.auteur = Auteur.objects.create(nom="Auteur Test", pays="Haïti")
        self.cat = Categorie.objects.create(nom="Roman", slug="roman")
        self.livre = Livre.objects.create(
            titre="Livre Test",
            isbn="978-0-00-000001-1",
            annee_publication=2025,
            auteur=self.auteur,
            exemplaires_total=1,
            exemplaires_disponibles=1,
        )
        self.livre.categories.add(self.cat)

    def test_emprunt_et_retour_atomique_et_cas_limite(self):
        futur = timezone.localdate() + timedelta(days=7)
        emprunt = emprunter_livre(
            utilisateur=self.lecteur1, livre_id=self.livre.pk, date_retour_prevue=futur
        )
        self.livre.refresh_from_db()
        self.assertEqual(self.livre.exemplaires_disponibles, 0)

        with self.assertRaises(RegleMetierError):
            emprunter_livre(
                utilisateur=self.lecteur2, livre_id=self.livre.pk, date_retour_prevue=futur
            )

        retourne, _ = retourner_livre(emprunt_id=emprunt.pk, utilisateur=self.lecteur1)
        self.assertEqual(retourne.statut, Emprunt.Statut.RETOURNE)
        self.livre.refresh_from_db()
        self.assertEqual(self.livre.exemplaires_disponibles, 1)

    def test_controle_acces_lecteur_vs_bibliothecaire(self):
        url_creer = reverse("catalogue:livre_creer")

        self.client.force_login(self.lecteur1)
        resp_lecteur = self.client.get(url_creer)
        self.assertEqual(resp_lecteur.status_code, 403)

        self.client.force_login(self.biblio)
        resp_biblio = self.client.get(url_creer)
        self.assertEqual(resp_biblio.status_code, 200)

    def test_refus_retour_emprunt_autre_utilisateur(self):
        futur = timezone.localdate() + timedelta(days=7)
        emprunt = emprunter_livre(
            utilisateur=self.lecteur1, livre_id=self.livre.pk, date_retour_prevue=futur
        )
        self.client.force_login(self.lecteur2)
        resp = self.client.post(reverse("catalogue:retourner", args=[emprunt.pk]))
        self.assertEqual(resp.status_code, 403)

    def test_parcours_catalogue_et_filtre(self):
        resp = self.client.get(reverse("catalogue:liste_livres"), {"q": "Livre Test"})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Livre Test")
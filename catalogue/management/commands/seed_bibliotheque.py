from datetime import timedelta

from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.utils import timezone

from catalogue.models import Auteur, Categorie, Emprunt, Livre


class Command(BaseCommand):
    help = "Charge des données de démonstration et deux comptes (lecteur, bibliothecaire)."

    def handle(self, *args, **options):
        lecteur_group, _ = Group.objects.get_or_create(name="lecteur")
        biblio_group, _ = Group.objects.get_or_create(name="bibliothecaire")

        lecteur, created_l = User.objects.get_or_create(
            username="lecteur_demo",
            defaults={"email": "lecteur@uniq.edu.ht", "first_name": "Lecteur"},
        )
        if created_l:
            lecteur.set_password("Lecteur123!")
            lecteur.save()
        lecteur.groups.add(lecteur_group)

        lecteur2, created_l2 = User.objects.get_or_create(
            username="lecteur2_demo",
            defaults={"email": "lecteur2@uniq.edu.ht", "first_name": "Lecteur2"},
        )
        if created_l2:
            lecteur2.set_password("Lecteur123!")
            lecteur2.save()
        lecteur2.groups.add(lecteur_group)

        biblio, created_b = User.objects.get_or_create(
            username="biblio_demo",
            defaults={
                "email": "biblio@uniq.edu.ht",
                "first_name": "Bibliothecaire",
                "is_staff": True,
            },
        )
        if created_b:
            biblio.set_password("Biblio123!")
            biblio.save()
        biblio.groups.add(biblio_group)

        categories_data = [
            ("Roman", "roman", "Œuvres narratives et littéraires."),
            ("Informatique", "informatique", "Programmation, réseaux, bases de données."),
            ("Sciences", "sciences", "Mathématiques, physique et sciences appliquées."),
            ("Histoire", "histoire", "Histoire générale et caribéenne."),
        ]
        categories = {}
        for nom, slug, desc in categories_data:
            cat, _ = Categorie.objects.get_or_create(
                slug=slug,
                defaults={"nom": nom, "description": desc},
            )
            categories[slug] = cat

        auteurs_data = [
            ("Jacques Roumain", "Haïti", "Écrivain et ethnologue haïtien."),
            ("Yanick Lahens", "Haïti", "Romancière haïtienne."),
            ("Dany Laferrière", "Haïti / Canada", "Écrivain et académicien."),
            ("Martin Kleppmann", "Royaume-Uni", "Ingénieur logiciel et auteur."),
            ("Donald Knuth", "États-Unis", "Informaticien, auteur de TAOCP."),
        ]
        auteurs = {}
        for nom, pays, bio in auteurs_data:
            aut, _ = Auteur.objects.get_or_create(
                nom=nom,
                defaults={"pays": pays, "biographie": bio},
            )
            auteurs[nom] = aut

        livres_data = [
            ("Gouverneurs de la rosée", "978-2-07-036822-8", 1944, 4, 3, "Jacques Roumain", ["roman", "histoire"]),
            ("Bain de lune", "978-2-26-002841-2", 2014, 3, 3, "Yanick Lahens", ["roman"]),
            ("L'énigme du retour", "978-2-24-674351-4", 2009, 2, 2, "Dany Laferrière", ["roman"]),
            ("Designing Data-Intensive Applications", "978-1-44-937332-0", 2017, 5, 4, "Martin Kleppmann", ["informatique"]),
            ("The Art of Computer Programming Vol. 1", "978-0-20-189683-1", 1997, 2, 2, "Donald Knuth", ["informatique", "sciences"]),
            ("Pays sans chapeau", "978-2-24-652091-7", 1996, 3, 3, "Dany Laferrière", ["roman"]),
            ("Douceur du large", "978-2-26-005118-2", 2018, 2, 2, "Yanick Lahens", ["roman", "histoire"]),
            ("Fondements d'algorithmique", "978-9-99-350001-1", 2020, 4, 4, "Donald Knuth", ["informatique", "sciences"]),
            ("Architectures distribuées", "978-9-99-350002-8", 2022, 3, 3, "Martin Kleppmann", ["informatique"]),
            ("Chroniques d'Haïti", "978-9-99-350003-5", 2011, 2, 1, "Jacques Roumain", ["histoire"]),
            ("Dernier exemplaire test", "978-9-99-350004-2", 2024, 1, 1, "Yanick Lahens", ["sciences"]),
        ]

        livres_objs = []
        for titre, isbn, annee, total, dispo, aut_nom, cats in livres_data:
            livre, _ = Livre.objects.get_or_create(
                isbn=isbn,
                defaults={
                    "titre": titre,
                    "annee_publication": annee,
                    "exemplaires_total": total,
                    "exemplaires_disponibles": dispo,
                    "auteur": auteurs[aut_nom],
                },
            )
            livre.categories.set([categories[s] for s in cats])
            livres_objs.append(livre)

        today = timezone.localdate()
        Emprunt.objects.get_or_create(
            livre=livres_objs[0],
            emprunteur=lecteur,
            statut=Emprunt.Statut.EN_COURS,
            defaults={
                "date_emprunt": today - timedelta(days=3),
                "date_retour_prevue": today + timedelta(days=11),
            },
        )
        Emprunt.objects.get_or_create(
            livre=livres_objs[9],
            emprunteur=lecteur2,
            statut=Emprunt.Statut.EN_COURS,
            defaults={
                "date_emprunt": today - timedelta(days=20),
                "date_retour_prevue": today - timedelta(days=6),
            },
        )

        self.stdout.write(self.style.SUCCESS("Seed bibliothèque uniQ terminé avec succès."))
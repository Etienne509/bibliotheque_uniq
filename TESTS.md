# Plan et résultats de tests

Exécution : `python manage.py test -v 2`

- Règles métier (`test_emprunt_et_retour_atomique_et_cas_limite`) : décrément du stock, blocage si 0 exemplaire, restauration au retour.
- Contrôle d'accès (`test_controle_acces_lecteur_vs_bibliothecaire`) : `403` pour lecteur, `200` pour bibliothécaire.
- Isolation des données (`test_refus_retour_emprunt_autre_utilisateur`) : `403` si un lecteur tente de retourner l'emprunt d'un autre.
- Catalogue (`test_parcours_catalogue_et_filtre`) : recherche et affichage.

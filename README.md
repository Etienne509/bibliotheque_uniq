# Bibliothèque uniQ

Application web Django de gestion de bibliothèque (catalogue, catégories, auteurs, prêts et retours) réalisée dans le cadre du cours de Développement d'applications web 2 (Université Quisqueya).

## Installation locale
1. Créer et activer l'environnement virtuel : `python -m venv .venv`
2. Installer les dépendances : `pip install -r requirements.txt`
3. Appliquer les migrations : `python manage.py migrate`
4. Charger les données de démo : `python manage.py seed_bibliotheque`
5. Lancer le serveur : `python manage.py runserver`

## Comptes de démonstration
- Lecteur : `lecteur_demo` / `Lecteur123!`
- Bibliothécaire : `biblio_demo` / `Biblio123!`

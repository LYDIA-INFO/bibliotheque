# Bibliothèque : auteurs, livres et lecteurs (Django)

## Installation
Python 3.12 ou plus récent est nécessaire.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser # pour accéder à /admin/
python manage.py runserver
```

Application : http://127.0.0.1:8000/ — Administration : http://127.0.0.1:8000/admin/

Il faut créer un compte (ou se connecter) pour ajouter des données.

## Parcours
1. Créer des auteurs.
2. Créer des livres en choisissant leur auteur.
3. Créer des lecteurs et sélectionner les livres lus.
4. Consulter les trois listes.

## Tests
```bash
python manage.py test
```

## Organisation
- `library/models.py` : `Author`, `Book` (ForeignKey), `Reader` (ManyToManyField)
- `library/forms.py` : les trois `ModelForm`
- `library/views.py` : listes et créations
- `library/urls.py`, `library/admin.py`
- `library/templates/library/` : pages héritant de `layout.html`

La clé secrète et `DEBUG=True` conviennent au développement local uniquement.

## Ajouter un lecteur
Réservé aux administrateurs : `python manage.py createsuperuser`.
Depuis le site : saisir le code `ADMIN_CODE` (settings.py) à l'inscription.

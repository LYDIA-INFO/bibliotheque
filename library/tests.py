from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Author, Book


class RolesTests(TestCase):
    def setUp(self):
        author = Author.objects.create(last_name="Hugo", first_name="Victor")
        self.book = Book.objects.create(title="Les Misérables", year=1862, author=author)
        User.objects.create_user("lea@example.com", password="secret-42x")
        User.objects.create_user("chef", password="secret-42x", is_staff=True)

    def connexion(self, username, role):
        return self.client.post(reverse("library:login"),
                                {"username": username, "password": "secret-42x", "role": role})

    def test_lecteur_consulte_et_emprunte(self):
        self.assertContains(self.connexion("lea@example.com", "admin"), "pas admin")
        self.connexion("lea@example.com", "reader")
        for name in ["author_create", "book_create", "reader_create"]:
            self.assertEqual(self.client.get(reverse("library:" + name)).status_code, 403)
        url = reverse("library:borrow", args=[self.book.pk])
        self.client.post(url)
        self.book.refresh_from_db()
        self.assertEqual(self.book.borrower.user.username, "lea@example.com")
        self.assertEqual(self.book.days_left, 15)
        self.client.logout()
        self.assertContains(self.client.get(reverse("library:books")), "Emprunté par")
        self.connexion("lea@example.com", "reader")
        self.assertContains(self.client.get(reverse("library:books")), "15 jours restants")
        Book.objects.update(borrowed_at=timezone.localdate() - timedelta(days=17))
        self.assertContains(self.client.get(reverse("library:readers")), "En retard de 2 jours")
        self.client.post(url)
        self.book.refresh_from_db()
        self.assertIsNone(self.book.borrower)

    def test_admin_ajoute(self):
        self.connexion("chef", "admin")
        response = self.client.post(reverse("library:reader_create"), {"name": "Bob"})
        self.assertRedirects(response, reverse("library:readers"))
        self.assertContains(self.client.get(reverse("library:readers")), "Ajouté par chef")
        from .models import Reader
        url = reverse("library:reader_account", args=[Reader.objects.get(name="Bob").pk])
        response = self.client.post(url, {"email": "bob@example.com",
                                          "password1": "Livre-Secret-42", "password2": "Livre-Secret-42"})
        self.assertRedirects(response, reverse("library:readers"))
        self.assertEqual(Reader.objects.get(name="Bob").user.username, "bob@example.com")

from django.conf import settings
from django.db import models
from django.utils import timezone


def created_by_field():
    return models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                             blank=True, editable=False, related_name="+", verbose_name="ajouté par")


class Author(models.Model):
    created_by = created_by_field()
    last_name = models.CharField("nom", max_length=100)
    first_name = models.CharField("prénom", max_length=100)
    nationality = models.CharField("nationalité", max_length=80, blank=True, default="")
    birth_date = models.DateField("date de naissance", blank=True, null=True)
    biography = models.TextField("biographie", blank=True, default="")

    class Meta:
        verbose_name = "auteur"
        ordering = ["last_name", "first_name"]

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Book(models.Model):
    created_by = created_by_field()
    title = models.CharField("titre", max_length=200)
    year = models.PositiveIntegerField("année de publication")
    author = models.ForeignKey(
        Author, on_delete=models.CASCADE, related_name="books", verbose_name="auteur"
    )
    genre = models.CharField("genre", max_length=30, blank=True, default="", choices=[
        (g, g) for g in ["Roman", "Poésie", "Théâtre", "Science-fiction", "Policier", "Histoire", "Autre"]])
    pages = models.PositiveIntegerField("nombre de pages", blank=True, null=True)
    borrower = models.ForeignKey("Reader", on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name="loans", verbose_name="emprunté par")
    borrowed_at = models.DateField("emprunté le", null=True, blank=True)
    LOAN_DAYS = 15

    @property
    def days_left(self):
        """Jours restants avant le retour (négatif en cas de retard)."""
        start = self.borrowed_at or timezone.localdate()
        return self.LOAN_DAYS - (timezone.localdate() - start).days

    @property
    def late_days(self):
        return max(-self.days_left, 0)

    @property
    def time_percent(self):
        return max(self.days_left, 0) * 100 // self.LOAN_DAYS

    summary = models.TextField("résumé", blank=True, default="")

    class Meta:
        verbose_name = "livre"
        ordering = ["title"]

    def __str__(self):
        return f"{self.title} ({self.year})"


class Reader(models.Model):
    created_by = created_by_field()
    name = models.CharField("nom", max_length=100)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True)
    email = models.EmailField("adresse e-mail", blank=True, default="")
    birth_date = models.DateField("date de naissance", blank=True, null=True)
    address = models.CharField("adresse", max_length=200, blank=True, default="")
    city = models.CharField("ville", max_length=80, blank=True, default="")
    books = models.ManyToManyField(
        Book, blank=True, related_name="readers", verbose_name="livres lus"
    )

    class Meta:
        verbose_name = "lecteur"
        ordering = ["name"]

    def __str__(self):
        return self.name

from django import forms
from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Author, Book, Reader


class Bootstrap:
    """Ajoute les classes Bootstrap aux champs."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxSelectMultiple):
                css = "form-check-input me-2"
            elif isinstance(widget, forms.Select):
                css = "form-select"
            else:
                css = "form-control"
            widget.attrs["class"] = css


class AuthorForm(Bootstrap, forms.ModelForm):
    class Meta:
        model = Author
        fields = ["last_name", "first_name", "nationality", "birth_date", "biography"]
        widgets = {"birth_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
                   "biography": forms.Textarea(attrs={"rows": 3})}


class BookForm(Bootstrap, forms.ModelForm):
    class Meta:
        model = Book
        fields = ["title", "author", "year", "genre", "pages", "summary"]
        widgets = {"summary": forms.Textarea(attrs={"rows": 3})}


class ReaderForm(Bootstrap, forms.ModelForm):
    class Meta:
        model = Reader
        fields = ["name", "birth_date", "address", "email", "books"]
        widgets = {"books": forms.CheckboxSelectMultiple,
                   "birth_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if Reader.objects.filter(name__iexact=name).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Ce lecteur existe déjà.")
        return name


class SignupForm(Bootstrap, UserCreationForm):
    last_name = forms.CharField(label="Nom", max_length=45)
    first_name = forms.CharField(label="Prénom", max_length=45)
    birth_date = forms.DateField(label="Date de naissance", widget=forms.DateInput(attrs={"type": "date"}))
    address = forms.CharField(label="Adresse", max_length=200)
    email = forms.EmailField(label="Adresse e-mail", max_length=100)

    books = forms.ModelMultipleChoiceField(
        label="Livres déjà lus", queryset=Book.objects.all(), required=False,
        widget=forms.CheckboxSelectMultiple)

    admin_code = forms.CharField(
        label="Code administrateur (facultatif)", required=False, widget=forms.PasswordInput,
        help_text="À remplir uniquement pour créer un compte admin.")

    class Meta(UserCreationForm.Meta):
        fields = ["last_name", "first_name", "email"]

    field_order = ["last_name", "first_name", "birth_date", "address", "email", "password1", "password2", "books", "admin_code"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].help_text = (
            "Au moins 8 caractères, pas uniquement des chiffres, ni trop courant ni proche de vos informations.")
        self.fields["password2"].help_text = ""

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError("Un compte existe déjà avec cette adresse.")
        return email

    def clean_admin_code(self):
        code = self.cleaned_data["admin_code"]
        if code and code != settings.ADMIN_CODE:
            raise forms.ValidationError("Code administrateur incorrect.")
        return code

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_staff = bool(self.cleaned_data["admin_code"])
        user.username = user.email
        user.save()
        data = self.cleaned_data
        name = f"{data['first_name']} {data['last_name']}"
        # Réutilise la fiche lecteur sans compte du même nom au lieu d'en créer une deuxième.
        reader = Reader.objects.filter(user=None, name__iexact=name).first() or Reader(name=name)
        reader.user, reader.email = user, user.email
        reader.created_by = reader.created_by or user
        reader.birth_date, reader.address = data["birth_date"], data["address"]
        reader.save()
        reader.books.add(*data["books"])
        return user


class ReaderAccountForm(Bootstrap, UserCreationForm):
    """Crée le compte d'un lecteur déjà enregistré."""
    email = forms.EmailField(label="Adresse e-mail", max_length=100)

    class Meta(UserCreationForm.Meta):
        fields = ["email"]

    clean_email = SignupForm.clean_email

    def save_for(self, reader):
        user = super().save(commit=False)
        user.username = user.email
        user.first_name, _, user.last_name = reader.name.partition(" ")
        user.save()
        reader.user, reader.email = user, user.email
        reader.save()


class LoginForm(Bootstrap, AuthenticationForm):
    role = forms.ChoiceField(label="Je me connecte en tant que",
                             choices=[("reader", "Lecteur"), ("admin", "Administrateur")])

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if self.cleaned_data.get("role") == "admin" and not user.is_staff:
            raise forms.ValidationError("Vous n’êtes pas admin : choisissez « Lecteur ».")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Adresse e-mail"

    def clean_username(self):
        name = self.cleaned_data["username"]
        return name.lower() if "@" in name else name

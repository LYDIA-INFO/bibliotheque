from django.contrib.auth import login
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import AuthorForm, BookForm, LoginForm, ReaderAccountForm, ReaderForm, SignupForm
from .models import Author, Book, Reader


def book_list(request):
    books = Book.objects.select_related("author", "borrower__user", "created_by").prefetch_related("readers")
    return render(request, "library/books.html", {"books": books})


def author_list(request):
    return render(request, "library/authors.html", {"authors": Author.objects.select_related("created_by")})


def reader_list(request):
    readers = Reader.objects.select_related("user", "created_by").prefetch_related("books__author", "loans")
    return render(request, "library/readers.html", {"readers": readers})


def create_object(request, form_class, title, success_url):
    """Logique commune aux trois formulaires de création."""
    form = form_class(request.POST or None)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.created_by = request.user
        obj.save()
        form.save_m2m()
        return redirect(success_url)
    return render(request, "library/form.html", {"form": form, "title": title})


def admin_required(label):
    """Réservé à un admin connecté en mode administrateur."""
    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not (request.user.is_staff and request.session.get("admin")):
                return render(request, "library/not_admin.html", {"label": label}, status=403)
            return view(request, *args, **kwargs)
        return wrapper
    return decorator


@admin_required("un auteur")
def author_create(request):
    return create_object(request, AuthorForm, "Créer un auteur", "library:authors")


@admin_required("un livre")
def book_create(request):
    return create_object(request, BookForm, "Créer un livre", "library:books")


@admin_required("un lecteur")
def reader_create(request):
    return create_object(request, ReaderForm, "Créer un lecteur", "library:readers")


@admin_required("un compte lecteur")
def reader_account(request, pk):
    reader = get_object_or_404(Reader, pk=pk, user=None)
    form = ReaderAccountForm(request.POST or None, initial={"email": reader.email})
    if request.method == "POST" and form.is_valid():
        form.save_for(reader)
        return redirect("library:readers")
    return render(request, "library/form.html",
                  {"form": form, "title": f"Créer le compte de {reader.name}"})


class Login(LoginView):
    template_name = "library/form.html"
    authentication_form = LoginForm
    extra_context = {"title": "Connexion"}

    def form_valid(self, form):
        response = super().form_valid(form)
        self.request.session["admin"] = form.cleaned_data["role"] == "admin"
        return response


@require_POST
@login_required
def borrow(request, pk):
    """Emprunte un livre libre, ou rend le sien."""
    reader, _ = Reader.objects.get_or_create(
        user=request.user, defaults={"name": request.user.username}
    )
    book = get_object_or_404(Book, pk=pk)
    if book.borrower == reader:
        Book.objects.filter(pk=pk).update(borrower=None, borrowed_at=None)
    elif Book.objects.filter(pk=pk, borrower=None).update(borrower=reader, borrowed_at=timezone.localdate()):
        reader.books.add(book)
    return redirect("library:books")


def home(request):
    context = {
        "book_count": Book.objects.count(),
        "author_count": Author.objects.count(),
        "reader_count": Reader.objects.count(),
        "latest": Book.objects.select_related("author").order_by("-pk")[:4],
    }
    return render(request, "library/home.html", context)


def signup(request):
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        request.session["admin"] = user.is_staff
        return redirect("library:readers")
    return render(request, "library/form.html", {"form": form, "title": "Créer mon compte lecteur"})


@login_required
def account(request):
    reader, _ = Reader.objects.get_or_create(
        user=request.user, defaults={"name": request.user.username}
    )
    form = ReaderForm(request.POST or None, instance=reader)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("library:readers")
    return render(request, "library/form.html", {"form": form, "title": "Mon espace lecteur"})

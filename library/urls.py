from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "library"

urlpatterns = [
    path("", views.home, name="home"),
    path("books/", views.book_list, name="books"),
    path("signup/", views.signup, name="signup"),
    path("account/", views.account, name="account"),
    path("readers/<int:pk>/account/", views.reader_account, name="reader_account"),
    path("login/", views.Login.as_view(), name="login"),
    path("books/<int:pk>/borrow/", views.borrow, name="borrow"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("authors/", views.author_list, name="authors"),
    path("readers/", views.reader_list, name="readers"),
    path("books/create/", views.book_create, name="book_create"),
    path("authors/create/", views.author_create, name="author_create"),
    path("readers/create/", views.reader_create, name="reader_create"),
]

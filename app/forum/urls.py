from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("search/", views.search, name="search"),
    path("signup/", views.signup, name="signup"),
    path("login/", auth_views.LoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),  # POST only
    path("communities/", views.community_list, name="community_list"),
    path("communities/new/", views.community_create, name="community_create"),
    path("r/<slug:name>/", views.community_detail, name="community"),
    path("r/<slug:name>/join/", views.community_join, name="community_join"),
    path("submit/", views.post_create, name="post_create"),
    path("post/<int:pk>/delete/", views.post_delete, name="post_delete"),
    path("post/<int:pk>/comment/", views.comment_create, name="comment_create"),
    path("post/<int:pk>/<slug:slug>/", views.post_detail, name="post_detail"),  # keep after the fixed paths above
    path("comment/<int:pk>/delete/", views.comment_delete, name="comment_delete"),
    path("vote/<str:kind>/<int:pk>/<str:direction>/", views.vote, name="vote"),
    path("u/<str:username>/", views.profile, name="profile"),
]

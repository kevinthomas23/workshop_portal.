from django.urls import path

from . import views

app_name = "workshops"

urlpatterns = [
    path("", views.workshop_list, name="list"),
    path("workshops/new/", views.workshop_create, name="create"),
    path("workshops/<int:pk>/", views.workshop_detail, name="detail"),
    path("workshops/<int:pk>/edit/", views.workshop_update, name="update"),
    path("workshops/<int:pk>/delete/", views.workshop_delete, name="delete"),
    path("workshops/<int:pk>/approve/", views.workshop_approve, name="approve"),
]

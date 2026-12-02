from django.urls import path

from . import views

app_name = "workshops"

urlpatterns = [
    path("", views.workshop_list, name="list"),
    path("workshops/new/", views.workshop_create, name="create"),
    path("workshops/<int:pk>/", views.workshop_detail, name="detail"),
    path("workshops/<int:pk>/edit/", views.workshop_update, name="update"),
    path("workshops/<int:pk>/delete/", views.workshop_delete, name="delete"),
    # approval workflow
    path("workshops/pending/", views.pending_proposals, name="pending"),
    path("workshops/<int:pk>/approve/", views.workshop_approve, name="approve"),
    path("workshops/<int:pk>/reject/", views.workshop_reject, name="reject"),
    path("my/proposals/", views.my_proposals, name="my_proposals"),
    # student registration
    path("workshops/<int:pk>/register/", views.workshop_register, name="register"),
    path("workshops/<int:pk>/unregister/", views.workshop_unregister, name="unregister"),
    path("my/registrations/", views.my_registrations, name="my_registrations"),
]

from django.urls import path
from . import views

urlpatterns = [
    path("", views.deck_list, name="deck_list"),
    path("create/", views.create_deck, name="create_deck"),
    path("<int:deck_id>/", views.study_deck, name="study_deck"),
    path("<int:deck_id>/manage/", views.manage_deck, name="manage_deck"),
    path("<int:deck_id>/edit/", views.update_deck, name="update_deck"),
    path("<int:deck_id>/delete/", views.delete_deck, name="delete_deck"),
    path("<int:deck_id>/toggle-publish/", views.toggle_publish_deck, name="toggle_publish_deck"),
    path("<int:deck_id>/cards/add/", views.add_card, name="add_card"),
    path("<int:deck_id>/cards/<int:card_id>/edit/", views.update_card, name="update_card"),
    path("<int:deck_id>/cards/<int:card_id>/delete/", views.delete_card, name="delete_card"),
]

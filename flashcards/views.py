from django.shortcuts import render, redirect, get_object_or_404
from django.http import Http404
from django.core.exceptions import PermissionDenied
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.db.models import Count
from django.utils.translation import gettext as _

from .models import Deck, Card
from .forms import DeckForm, CardForm


def is_expert_user(user):
    return user.is_authenticated and (user.role == "expert" or user.is_superuser)


def check_deck_owner(request, deck):
    if request.user != deck.author and not request.user.is_superuser:
        raise PermissionDenied()


def deck_list(request):
    public_decks = (
        Deck.objects.filter(is_published=True)
        .select_related("author")
        .annotate(cards_count=Count("cards"))
        .order_by("-updated_at")
    )

    my_decks = []
    if request.user.is_authenticated:
        my_decks = (
            Deck.objects.filter(author=request.user)
            .annotate(cards_count=Count("cards"))
            .order_by("-updated_at")
        )

    return render(
        request,
        "flashcards/deck_list.html",
        {
            "public_decks": public_decks,
            "my_decks": my_decks,
            "can_publish": is_expert_user(request.user),
        },
    )


@login_required
def create_deck(request):
    if request.method == "POST":
        form = DeckForm(request.POST)
        if form.is_valid():
            deck = form.save(commit=False)
            deck.author = request.user
            deck.is_published = False
            deck.save()
            messages.success(request, _("Набор карточек успешно создан. Теперь добавьте карточки!"))
            return redirect("manage_deck", deck_id=deck.id)
    else:
        form = DeckForm()

    return render(
        request,
        "flashcards/deck_form.html",
        {
            "form": form,
            "is_edit": False,
        },
    )


@login_required
def update_deck(request, deck_id):
    deck = get_object_or_404(Deck, pk=deck_id)
    check_deck_owner(request, deck)

    if request.method == "POST":
        form = DeckForm(request.POST, instance=deck)
        if form.is_valid():
            if form.has_changed():
                form.save()
                messages.success(request, _("Набор карточек успешно обновлен."))
            else:
                messages.info(request, _("Вы не внесли никаких изменений."))
            return redirect("manage_deck", deck_id=deck.id)
    else:
        form = DeckForm(instance=deck)

    return render(
        request,
        "flashcards/deck_form.html",
        {
            "form": form,
            "deck": deck,
            "is_edit": True,
        },
    )


@require_POST
@login_required
def delete_deck(request, deck_id):
    deck = get_object_or_404(Deck, pk=deck_id)
    check_deck_owner(request, deck)

    deck.delete()
    messages.success(request, _("Набор карточек успешно удален."))
    return redirect("deck_list")


@login_required
def manage_deck(request, deck_id):
    deck = get_object_or_404(Deck.objects.select_related("author"), pk=deck_id)
    check_deck_owner(request, deck)

    cards = deck.cards.all()
    card_form = CardForm()
    can_publish = is_expert_user(request.user) and deck.can_author_publish()

    return render(
        request,
        "flashcards/manage_deck.html",
        {
            "deck": deck,
            "cards": cards,
            "card_form": card_form,
            "can_publish": can_publish,
        },
    )


@require_POST
@login_required
def toggle_publish_deck(request, deck_id):
    deck = get_object_or_404(Deck.objects.select_related("author"), pk=deck_id)
    check_deck_owner(request, deck)

    if not is_expert_user(request.user) or not deck.can_author_publish():
        raise PermissionDenied()

    if deck.is_published:
        deck.is_published = False
        deck.save(update_fields=["is_published", "updated_at"])
        messages.success(request, _("Набор карточек переведен в черновик."))
    else:
        if deck.cards.count() == 0:
            messages.error(
                request,
                _("Нельзя опубликовать пустой набор карточек. Добавьте хотя бы одну карточку."),
            )
        else:
            deck.is_published = True
            deck.save(update_fields=["is_published", "updated_at"])
            messages.success(request, _("Набор карточек успешно опубликован для всех пользователей."))

    return redirect("manage_deck", deck_id=deck.id)


@require_POST
@login_required
def add_card(request, deck_id):
    deck = get_object_or_404(Deck.objects.select_related("author"), pk=deck_id)
    check_deck_owner(request, deck)

    card_form = CardForm(request.POST)
    if card_form.is_valid():
        card = card_form.save(commit=False)
        card.deck = deck
        card.order_num = deck.get_next_card_number()
        card.save()
        deck.save(update_fields=["updated_at"])
        messages.success(request, _("Карточка добавлена."))
        return redirect("manage_deck", deck_id=deck.id)

    cards = deck.cards.all()
    can_publish = is_expert_user(request.user) and deck.can_author_publish()
    return render(
        request,
        "flashcards/manage_deck.html",
        {
            "deck": deck,
            "cards": cards,
            "card_form": card_form,
            "can_publish": can_publish,
        },
    )


@login_required
def update_card(request, deck_id, card_id):
    deck = get_object_or_404(Deck, pk=deck_id)
    check_deck_owner(request, deck)
    card = get_object_or_404(Card, pk=card_id, deck=deck)

    if request.method == "POST":
        form = CardForm(request.POST, instance=card)
        if form.is_valid():
            form.save()
            deck.save(update_fields=["updated_at"])
            messages.success(request, _("Карточка успешно обновлена."))
            return redirect("manage_deck", deck_id=deck.id)
    else:
        form = CardForm(instance=card)

    return render(
        request,
        "flashcards/card_form.html",
        {
            "form": form,
            "deck": deck,
            "card": card,
        },
    )


@require_POST
@login_required
def delete_card(request, deck_id, card_id):
    deck = get_object_or_404(Deck, pk=deck_id)
    check_deck_owner(request, deck)
    card = get_object_or_404(Card, pk=card_id, deck=deck)

    was_published = deck.is_published
    card.delete()
    deck.refresh_from_db()

    if was_published and not deck.is_published:
        messages.warning(
            request,
            _("Карточка удалена. Набор переведен в черновик, так как в нем не осталось карточек."),
        )
    else:
        messages.success(request, _("Карточка удалена."))

    return redirect("manage_deck", deck_id=deck.id)


def study_deck(request, deck_id):
    deck = get_object_or_404(Deck.objects.select_related("author"), pk=deck_id)
    is_owner_or_admin = request.user.is_authenticated and (
        request.user == deck.author or request.user.is_superuser
    )

    if not deck.is_published and not is_owner_or_admin:
        raise Http404(_("Набор карточек не найден."))

    cards = list(deck.cards.all())
    cards_data = [
        {
            "id": c.id,
            "term": c.term,
            "definition": c.definition,
        }
        for c in cards
    ]

    return render(
        request,
        "flashcards/study_deck.html",
        {
            "deck": deck,
            "cards": cards,
            "cards_data": cards_data,
            "is_owner_or_admin": is_owner_or_admin,
        },
    )

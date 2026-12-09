from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

from .models import Deck, Card

User = get_user_model()


class FlashcardsBaseTest(TestCase):
    def setUp(self):
        self.expert = User.objects.create_user(
            username="fc_expert",
            password="password123",
            email="fc_expert@test.com",
            first_name="Баир",
            last_name="Доржиев",
            role="expert",
        )
        self.other_expert = User.objects.create_user(
            username="fc_expert2",
            password="password123",
            email="fc_expert2@test.com",
            first_name="Алдар",
            last_name="Бадмаев",
            role="expert",
        )
        self.student = User.objects.create_user(
            username="fc_student",
            password="password123",
            email="fc_student@test.com",
            first_name="Аюна",
            last_name="Цыренова",
            role="student",
        )

        # Published deck by expert
        self.public_deck = Deck.objects.create(
            title="Приветствия",
            description="Базовые фразы приветствия",
            author=self.expert,
        )
        self.public_card = Card.objects.create(
            deck=self.public_deck,
            term="Сайн байна",
            definition="Здравствуйте",
        )
        self.public_deck.is_published = True
        self.public_deck.save()

        # Private deck by student
        self.student_deck = Deck.objects.create(
            title="Мои слова",
            description="Личный список",
            author=self.student,
        )
        self.student_card = Card.objects.create(
            deck=self.student_deck,
            term="Нохой",
            definition="Собака",
        )


class FlashcardsModelTest(FlashcardsBaseTest):
    def test_student_cannot_publish_deck_in_model(self):
        self.student_deck.is_published = True
        with self.assertRaises(ValidationError):
            self.student_deck.clean()

        # Even if save() is called directly without clean(), it resets is_published to False
        self.student_deck.save()
        self.student_deck.refresh_from_db()
        self.assertFalse(self.student_deck.is_published)

    def test_expert_cannot_publish_empty_deck(self):
        empty_deck = Deck.objects.create(title="Пустой", author=self.expert)
        empty_deck.is_published = True
        with self.assertRaises(ValidationError):
            empty_deck.clean()

        empty_deck.save()
        empty_deck.refresh_from_db()
        self.assertFalse(empty_deck.is_published)

    def test_deleting_last_card_unpublishes_deck(self):
        self.assertTrue(self.public_deck.is_published)
        self.public_card.delete()
        self.public_deck.refresh_from_db()
        self.assertFalse(self.public_deck.is_published)

    def test_card_order_num_increments_automatically(self):
        c2 = Card.objects.create(deck=self.student_deck, term="Мисгэй", definition="Кошка")
        c3 = Card.objects.create(deck=self.student_deck, term="Морин", definition="Лошадь")
        self.assertEqual(self.student_card.order_num, 1)
        self.assertEqual(c2.order_num, 2)
        self.assertEqual(c3.order_num, 3)


class FlashcardsViewsTest(FlashcardsBaseTest):
    def test_anonymous_sees_only_public_decks(self):
        response = self.client.get(reverse("deck_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Приветствия")
        self.assertNotContains(response, "Мои слова")

    def test_anonymous_can_study_public_deck_but_not_private(self):
        res_public = self.client.get(reverse("study_deck", args=[self.public_deck.id]))
        self.assertEqual(res_public.status_code, 200)
        self.assertContains(res_public, "Сайн байна")

        res_private = self.client.get(reverse("study_deck", args=[self.student_deck.id]))
        self.assertEqual(res_private.status_code, 404)

    def test_anonymous_redirected_on_create(self):
        response = self.client.get(reverse("create_deck"))
        self.assertEqual(response.status_code, 302)

    def test_student_can_create_manage_and_study_own_deck(self):
        self.client.force_login(self.student)

        # Create deck
        res_create = self.client.post(
            reverse("create_deck"),
            {"title": "Животные", "description": "Домашние животные"},
        )
        new_deck = Deck.objects.get(title="Животные", author=self.student)
        self.assertRedirects(res_create, reverse("manage_deck", args=[new_deck.id]))
        self.assertFalse(new_deck.is_published)

        # Add card
        res_add = self.client.post(
            reverse("add_card", args=[new_deck.id]),
            {"term": "Үнеэн", "definition": "Корова"},
        )
        self.assertRedirects(res_add, reverse("manage_deck", args=[new_deck.id]))
        self.assertEqual(new_deck.cards.count(), 1)
        card = new_deck.cards.first()

        # Study own private deck
        res_study = self.client.get(reverse("study_deck", args=[new_deck.id]))
        self.assertEqual(res_study.status_code, 200)
        self.assertContains(res_study, "Үнеэн")

        # Update card
        res_upd_card = self.client.post(
            reverse("update_card", args=[new_deck.id, card.id]),
            {"term": "Үнеэн", "definition": "Корова (домашняя)"},
        )
        self.assertRedirects(res_upd_card, reverse("manage_deck", args=[new_deck.id]))
        card.refresh_from_db()
        self.assertEqual(card.definition, "Корова (домашняя)")

        # Update deck
        res_upd_deck = self.client.post(
            reverse("update_deck", args=[new_deck.id]),
            {"title": "Животные Бурятии", "description": "Обновлено"},
        )
        self.assertRedirects(res_upd_deck, reverse("manage_deck", args=[new_deck.id]))
        new_deck.refresh_from_db()
        self.assertEqual(new_deck.title, "Животные Бурятии")

        # Delete card
        res_del_card = self.client.post(reverse("delete_card", args=[new_deck.id, card.id]))
        self.assertRedirects(res_del_card, reverse("manage_deck", args=[new_deck.id]))
        self.assertEqual(new_deck.cards.count(), 0)

        # Delete deck
        res_del_deck = self.client.post(reverse("delete_deck", args=[new_deck.id]))
        self.assertRedirects(res_del_deck, reverse("deck_list"))
        self.assertFalse(Deck.objects.filter(pk=new_deck.id).exists())

    def test_student_cannot_publish_deck(self):
        self.client.force_login(self.student)

        # Manage page should not render publish action for student
        res_manage = self.client.get(reverse("manage_deck", args=[self.student_deck.id]))
        self.assertEqual(res_manage.status_code, 200)
        self.assertNotContains(res_manage, reverse("toggle_publish_deck", args=[self.student_deck.id]))

        # Direct POST to toggle_publish_deck returns 403
        res_pub = self.client.post(reverse("toggle_publish_deck", args=[self.student_deck.id]))
        self.assertEqual(res_pub.status_code, 403)
        self.student_deck.refresh_from_db()
        self.assertFalse(self.student_deck.is_published)

    def test_expert_can_publish_and_unpublish_non_empty_deck(self):
        self.client.force_login(self.expert)
        draft_deck = Deck.objects.create(title="Числа", author=self.expert)

        # Cannot publish while empty
        res_empty_pub = self.client.post(reverse("toggle_publish_deck", args=[draft_deck.id]))
        self.assertRedirects(res_empty_pub, reverse("manage_deck", args=[draft_deck.id]))
        draft_deck.refresh_from_db()
        self.assertFalse(draft_deck.is_published)

        # Add a card and publish
        Card.objects.create(deck=draft_deck, term="Нэгэн", definition="Один")
        res_pub = self.client.post(reverse("toggle_publish_deck", args=[draft_deck.id]))
        self.assertRedirects(res_pub, reverse("manage_deck", args=[draft_deck.id]))
        draft_deck.refresh_from_db()
        self.assertTrue(draft_deck.is_published)

        # Unpublish back to draft
        res_unpub = self.client.post(reverse("toggle_publish_deck", args=[draft_deck.id]))
        self.assertRedirects(res_unpub, reverse("manage_deck", args=[draft_deck.id]))
        draft_deck.refresh_from_db()
        self.assertFalse(draft_deck.is_published)

    def test_users_cannot_modify_or_view_other_users_private_decks(self):
        self.client.force_login(self.other_expert)

        # Cannot study student's private deck
        self.assertEqual(
            self.client.get(reverse("study_deck", args=[self.student_deck.id])).status_code,
            404,
        )
        # Cannot manage/edit/delete/add card to another user's deck
        self.assertEqual(
            self.client.get(reverse("manage_deck", args=[self.public_deck.id])).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(reverse("update_deck", args=[self.public_deck.id]), {"title": "Hack"}).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(reverse("delete_deck", args=[self.public_deck.id])).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                reverse("add_card", args=[self.public_deck.id]),
                {"term": "X", "definition": "Y"},
            ).status_code,
            403,
        )

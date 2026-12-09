from django.db import models
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxLengthValidator
from django.db.models import Max
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.utils.translation import gettext_lazy as _
from users.models import MyUser


class Deck(models.Model):
    title = models.CharField(
        _("Название набора"),
        max_length=120,
        validators=[MaxLengthValidator(120, message=_("Название набора не может быть длиннее 120 символов."))],
    )
    description = models.TextField(
        _("Описание набора"),
        blank=True,
        default="",
        validators=[MaxLengthValidator(1000, message=_("Описание набора не может быть длиннее 1000 символов."))],
    )
    author = models.ForeignKey(
        MyUser,
        on_delete=models.CASCADE,
        related_name="decks",
        verbose_name=_("Автор"),
    )
    is_published = models.BooleanField(default=False, verbose_name=_("Опубликовано"))
    created_at = models.DateTimeField(_("Дата создания"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Последнее изменение"), auto_now=True)

    class Meta:
        ordering = ["-updated_at", "-created_at"]
        verbose_name = _("Набор карточек")
        verbose_name_plural = _("Наборы карточек")

    def can_author_publish(self):
        if not self.author_id:
            return False
        return self.author.role == "expert" or self.author.is_superuser

    def clean(self):
        if self.is_published:
            if self.author_id and not self.can_author_publish():
                raise ValidationError(
                    _('Публиковать наборы карточек для всех могут только пользователи с ролью "Эксперт".')
                )
            if self.pk and self.cards.count() == 0:
                raise ValidationError(
                    _("Нельзя опубликовать пустой набор карточек. Добавьте хотя бы одну карточку.")
                )

    def get_next_card_number(self):
        stats = self.cards.aggregate(maximum=Max("order_num", default=0))
        return (stats["maximum"] or 0) + 1

    def save(self, *args, **kwargs):
        if self.is_published:
            if self.author_id and not self.can_author_publish():
                self.is_published = False
            elif self.pk and self.cards.count() == 0:
                self.is_published = False
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} ({self.author.username})"


class Card(models.Model):
    deck = models.ForeignKey(
        Deck,
        on_delete=models.CASCADE,
        related_name="cards",
        verbose_name=_("Набор карточек"),
    )
    term = models.CharField(
        _("Термин (лицевая сторона)"),
        max_length=255,
        validators=[MaxLengthValidator(255, message=_("Термин не может быть длиннее 255 символов."))],
    )
    definition = models.TextField(
        _("Перевод / определение (обратная сторона)"),
        validators=[MaxLengthValidator(1000, message=_("Определение не может быть длиннее 1000 символов."))],
    )
    order_num = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        verbose_name=_("Порядковый номер"),
    )

    class Meta:
        ordering = ["order_num", "id"]
        verbose_name = _("Карточка")
        verbose_name_plural = _("Карточки")

    def save(self, *args, **kwargs):
        if not self.pk and (not self.order_num or self.deck.cards.filter(order_num=self.order_num).exists()):
            self.order_num = self.deck.get_next_card_number()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.term} — {self.definition[:40]}"


@receiver(post_delete, sender=Card)
def unpublish_empty_deck_on_card_delete(sender, instance, **kwargs):
    deck_id = instance.deck_id
    if deck_id:
        deck = Deck.objects.filter(pk=deck_id, is_published=True).first()
        if deck and deck.cards.count() == 0:
            deck.is_published = False
            deck.save(update_fields=["is_published"])

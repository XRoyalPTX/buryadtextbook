from django import forms
from django.utils.translation import gettext_lazy as _
from .models import Deck, Card


class DeckForm(forms.ModelForm):
    class Meta:
        model = Deck
        fields = ["title", "description"]
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": _("Например: Базовые глаголы бурятского языка"),
                    "maxlength": "120",
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": _("Краткое описание набора (необязательно)"),
                    "maxlength": "1000",
                }
            ),
        }

    def clean_title(self):
        title = self.cleaned_data.get("title", "").strip()
        if not title:
            raise forms.ValidationError(_("Введите название набора."))
        return title


class CardForm(forms.ModelForm):
    class Meta:
        model = Card
        fields = ["term", "definition"]
        widgets = {
            "term": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": _("Слово или фраза (например: Сайн байна)"),
                    "maxlength": "255",
                }
            ),
            "definition": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 2,
                    "placeholder": _("Перевод или значение (например: Здравствуйте)"),
                    "maxlength": "1000",
                }
            ),
        }

    def clean_term(self):
        term = self.cleaned_data.get("term", "").strip()
        if not term:
            raise forms.ValidationError(_("Введите термин."))
        return term

    def clean_definition(self):
        definition = self.cleaned_data.get("definition", "").strip()
        if not definition:
            raise forms.ValidationError(_("Введите перевод или определение."))
        return definition

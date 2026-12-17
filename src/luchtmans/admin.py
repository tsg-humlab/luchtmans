from typing import Any

import requests

from django.conf import settings
from django.contrib import admin
from django.contrib.admin import AdminSite
from django.contrib.admin.widgets import RelatedFieldWidgetWrapper
from django.db.models import ManyToOneRel, Model
from django.forms import ModelForm
from django.forms.widgets import ChoiceWidget
from django.utils.safestring import mark_safe
from django.utils.translation import gettext_lazy as _
from django.utils import translation, html
from django.template.loader import get_template
from leaflet import DEFAULT_ZOOM

from modeltranslation.admin import TranslationAdmin
from leaflet.admin import LeafletGeoAdmin

from .models import (Country, Place, Street, Address, Person, PersonPersonRelation, RelationType, PeriodOfResidence,
                     Religion, PersonReligion, UniqueNameModel, Language, GenreParisianCategory, Work,
                     PersonWorkRelationRole, PersonWorkRelation, Format, STCNGenre, Edition, PersonEditionRelationRole,
                     PersonEditionRelation, Collection, ItemType, Page, Binding, Item, PersonTag, ItemTag, EditionTag,
                     WorkTag)
from .forms import ApiSelectWidget, ApiInfo


class WikidataMixin:
    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        api_info = ApiInfo(obj, self.model, 'wikidata_id', settings.WIKIDATA_URL, 'Wikidata',
                           fill_field_name=self.fill_field_name)

        if not obj:
            form.base_fields['wikidata_id'].widget = ApiSelectWidget(data_view='wikidata', api_info=api_info)
            return form

        language_code = translation.get_language()
        api_key = settings.WIKIDATA_API_KEY
        response = requests.get(settings.WIKIDATA_LABEL_URL.format(obj.wikidata_id, language_code),
                                headers={'accept': 'application/json', 'Authorization': f'Bearer {api_key}'})
        text = f"""
            <div>
                <b>{str(response.json())}</b>
                <span style='color: dimgray; margin-left: auto; margin-right: 0'>{obj.wikidata_id}</span>
            </div>
        """

        form.base_fields['wikidata_id'].widget = ApiSelectWidget(data_view='wikidata', api_info=api_info,
                                                                 choices=[(obj.wikidata_id, text)])
        return form


@admin.register(Country)
class CountryAdmin(WikidataMixin, LeafletGeoAdmin, TranslationAdmin):
    search_fields = ["name"]
    fill_field_name = 'country_wikidata'


@admin.register(Place)
class PlaceAdmin(WikidataMixin, LeafletGeoAdmin, TranslationAdmin):
    list_display = ["name", "country"]
    search_fields = ["name", "country__name"]
    list_filter = ["country"]
    autocomplete_fields = ["country"]
    fill_field_name = 'place_wikidata'


@admin.register(Street)
class StreetAdmin(WikidataMixin, LeafletGeoAdmin, admin.ModelAdmin):
    list_display = ["name", "place", "country"]
    search_fields = ["name", "place__name"]
    list_filter = ["place"]
    autocomplete_fields = ["place"]
    fill_field_name = 'street_wikidata'

    def country(self, obj):
        return obj.place.country


@admin.register(Address)
class AddressAdmin(WikidataMixin, LeafletGeoAdmin, admin.ModelAdmin):
    list_display = ["address", "place", "description", "streetname_old"]
    search_fields = ["description", "streetname_old", "house_number"]
    list_filter = ["street__place__name"]
    autocomplete_fields = ["street"]
    fill_field_name = 'address_wikidata'

    @admin.display(description=_("address"))
    def address(self, obj):
        return f'{obj.street} {obj.house_number}'

    @admin.display(description=_("place"), ordering='street__place')
    def place(self, obj):
        return obj.street.place


class RelatedPersonInline(admin.TabularInline):
    model = PersonPersonRelation
    fields = ["types", "to_person"]
    autocomplete_fields = ["types", "to_person"]
    extra = 0
    verbose_name = _("Related person")
    fk_name = "from_person"


class ReligionInline(admin.TabularInline):
    model = PersonReligion
    extra = 0
    verbose_name = _("Religious affiliation")


class PeriodOfResidenceInline(admin.TabularInline):
    model = PeriodOfResidence
    extra = 0
    autocomplete_fields = ["address"]


@admin.register(Person)
class PersonAdmin(WikidataMixin, admin.ModelAdmin):
    list_display = [
        "short_name",
        "sex",
        "place_of_birth", "date_of_birth",
        "place_of_death", "date_of_death",
        "wikidata_link"
    ]
    search_fields = ["short_name", "surname", "first_names"]
    autocomplete_fields = ["place_of_birth", "place_of_death", "tags"]
    list_filter = ["sex", "place_of_birth", "place_of_death", "religious_affiliation", "tags"]
    inlines = [RelatedPersonInline, ReligionInline, PeriodOfResidenceInline]
    fill_field_name = 'person_wikidata'

    def wikidata_link(self, obj):
        wikidata_id = html.escape(obj.wikidata_id)
        return mark_safe(f'<a href="https://www.wikidata.org/wiki/{wikidata_id}">{wikidata_id}</a>')


@admin.register(PersonPersonRelation)
class PersonPersonRelationAdmin(TranslationAdmin):
    list_display = ["from_person", "type", "to_person"]
    search_fields = ["from_person__short_name", "to_person__short_name", "types__text"]
    autocomplete_fields = ["from_person", "to_person", "types"]

    def type(self, obj):
        return ", ".join([_('is {type} of').format(type=type.text) for type in obj.types.all()])


@admin.register(RelationType)
class RelationTypeAdmin(admin.ModelAdmin):
    search_fields = ["text", "reverse"]
    autocomplete_fields = ["reverse"]


@admin.register(PeriodOfResidence)
class PeriodOfResidenceAdmin(admin.ModelAdmin):
    search_fields = ["person__short_name", "address__street__name", "address__street__place__name"]
    autocomplete_fields = ["person", "address"]


@admin.register(Religion)
class ReligionAdmin(TranslationAdmin):
    search_fields = ["name"]

# Register empty admin classes in one go
for model in [PersonWorkRelation, PersonEditionRelation]:
    base_class = TranslationAdmin if model.__base__ == UniqueNameModel else admin.ModelAdmin
    admin_class = type(model.__name__+'Admin', (base_class,), {})
    admin.site.register(model, admin_class)


@admin.register(Language)
class LanguageAdmin(TranslationAdmin):
    search_fields = ['name']


@admin.register(GenreParisianCategory)
class GenreParisianCategoryAdmin(TranslationAdmin):
    search_fields = ['name']


@admin.register(PersonWorkRelationRole)
class PersonWorkRelationRoleAdmin(TranslationAdmin):
    search_fields = ['name']


class AuthorInline(admin.TabularInline):
    model = PersonWorkRelation
    fields = ["work", "person", "role"]
    autocomplete_fields = ["person", "role"]
    extra = 0
    verbose_name = _("author")
    verbose_name_plural = _("authors")


@admin.register(Work)
class WorkAdmin(admin.ModelAdmin):
    list_display = ['title', 'authors_list', 'uncertain', 'language_list', 'viaf_id', 'genre_parisian_category', 'notes']
    search_fields = ['title']
    list_filter = ['uncertain', 'languages', 'genre_parisian_category', 'tags']
    autocomplete_fields = ['languages', 'genre_parisian_category', 'tags']
    inlines = [AuthorInline]

    @admin.display(description=_("authors"))
    def authors_list(self, obj):
        return ", ".join(obj.authors.values_list('short_name', flat=True))

    @admin.display(description=_("languages"))
    def language_list(self, obj):
        return ", ".join(obj.languages.values_list('name', flat=True))


@admin.register(STCNGenre)
class STCNGenreAdmin(TranslationAdmin):
    search_fields = ['name']


class PersonInline(admin.TabularInline):
    model = PersonEditionRelation
    fields = ["edition", "person", "role"]
    autocomplete_fields = ["person", "role"]
    extra = 0
    verbose_name = _("person")
    verbose_name_plural = _("persons")


@admin.register(PersonEditionRelationRole)
class PersonEditionRelationRoleAdmin(TranslationAdmin):
    search_fields = ['name']


class ExtraURLParamsRelatedFieldWidgetWrapper(RelatedFieldWidgetWrapper):
    def __init__(
        self,
        widget: ChoiceWidget,
        rel: ManyToOneRel,
        admin_site: AdminSite,
        can_add_related: bool | None = None,
        can_change_related: bool = False,
        can_delete_related: bool = False,
        can_view_related: bool = False,
        extra_url_params: None | dict = None
    ):
        super().__init__(widget, rel, admin_site, can_add_related, can_change_related, can_delete_related, can_view_related)
        self.extra_url_params = extra_url_params or {}

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        self.add_extra_url_params(context)
        return context

    def add_extra_url_params(self, context: dict[str, Any]):
        extra_url_params_list = [f'{name}={value}' for name, value in self.extra_url_params.items()]
        context["url_params"] = '&'.join([context["url_params"]] + extra_url_params_list)


@admin.register(Edition)
class EditionAdmin(admin.ModelAdmin):
    list_display = ['title', 'person_list', 'edition_uncertain', 'years', 'place_of_publication_list', 'language_list',
                    'volumes', 'stcn_genre_list', 'format', 'notes']
    search_fields = ['short_title', 'title']
    list_filter = ['edition_uncertain', 'places_of_publication', 'languages', 'stcn_genres', 'tags', 'format']
    autocomplete_fields = ['places_of_publication', 'languages', 'stcn_genres', 'work', 'tags', 'format']
    inlines = [PersonInline]
    fields = ['title', 'related_persons', 'stcn_id', 'edition_uncertain', 'year_of_publication_start', 'year_of_publication_end',
              'places_of_publication', 'volumes', 'languages', 'number_sheets', 'stcn_genres', 'notes', 'short_title', 'work', 
              'tags', 'format']
    readonly_fields = ['related_persons']

    class Media:
        js = ('update_url_parameters.js','update_url_parameters_edition_form.js')

    def related_persons(self, *args, **kwargs):
        context = getattr(self.response, 'context_data', None) or {}
        inline = context['inline_admin_formset'] = context['inline_admin_formsets'].pop(0)
        return get_template(inline.opts.template).render(context, self.request)

    def render_change_form(self, request, *args, **kwargs):
        self.request = request
        self.response = super().render_change_form(request, *args, **kwargs)
        return self.response

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        form.base_fields['title'].widget.attrs['class'] = 'vLargeTextField'
        self.add_url_extra_params(form, obj)
        return form

    def add_url_extra_params(self, form: type[ModelForm[Any]], obj: Edition | None):
        if not obj:
            return
        extra_url_params = {
            'title': obj.title,
            'languages': ",".join([str(id) for id in obj.languages.values_list('pk', flat=True)])
        }
        work_field = form.base_fields['work']
        work_field.widget = ExtraURLParamsRelatedFieldWidgetWrapper(work_field.widget.widget, work_field.widget.rel,
                                                                    self.admin_site, True, True, True, True,
                                                                    extra_url_params)

    @admin.display(description=_("persons"))
    def person_list(self, obj):
        return ", ".join([f'{relation.person} ({relation.role})' for relation in obj.persons.through.objects.all()])

    @admin.display(description=_("years"))
    def years(self, obj):
        return f'{obj.year_of_publication_start} - {obj.year_of_publication_end}'

    @admin.display(description=_("places"))
    def place_of_publication_list(self, obj):
        return ", ".join(obj.places_of_publication.values_list('name', flat=True))

    @admin.display(description=_("languages"))
    def language_list(self, obj):
        return ", ".join(obj.languages.values_list('name', flat=True))

    @admin.display(description=_("STCN genres"))
    def stcn_genre_list(self, obj):
        return ", ".join(obj.stcn_genres.values_list('name', flat=True))


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ['transcription_full', 'collection', 'type', 'non_book', 'transcription_incomplete', 'page', 'date',
                    'date_paid', 'edition_uncertain', 'volumes', 'number_of_copies', 'price', 'price_decimal', 'notes',
                    'work_in_progress']
    search_fields = ['transcription_full']
    autocomplete_fields = ['collection', 'type', 'page', 'editions', 'binding', 'languages', 'tags']
    list_filter = ['type', 'binding', 'languages', 'non_book', 'transcription_incomplete', 'date',
                    'date_paid', 'edition_uncertain', 'volumes', 'number_of_copies', 'tags']


@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    search_fields = ['short_title']


@admin.register(Binding)
class BindingAdmin(TranslationAdmin):
    search_fields = ['name']


@admin.register(ItemType)
class ItemTypeAdmin(TranslationAdmin):
    search_fields = ['name']


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    search_fields = ['name']


@admin.register(PersonTag)
class PersonTagAdmin(admin.ModelAdmin):
    search_fields = ['name']


@admin.register(ItemTag)
class PersonTagAdmin(admin.ModelAdmin):
    search_fields = ['name']


@admin.register(EditionTag)
class PersonTagAdmin(admin.ModelAdmin):
    search_fields = ['name']


@admin.register(WorkTag)
class PersonTagAdmin(admin.ModelAdmin):
    search_fields = ['name']


@admin.register(Format)
class FormatAdmin(admin.ModelAdmin):
    search_fields = ['name']

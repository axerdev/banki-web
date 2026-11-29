from django import template
from django.utils.safestring import mark_safe
from school.validators import clean_html

register = template.Library()


@register.filter
def richtext(value):
    # Import / ORM bulk művelet után is újraellenőrizzük a HTML-t.
    return mark_safe(clean_html(value))

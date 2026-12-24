from django import template
from django.utils import timezone
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter
def days_left(value):
    if not value:
        return None
    return (value - timezone.localdate()).days


@register.simple_tag(takes_context=True)
def nav_current(context, path, prefix=False):
    request = context.get("request")
    if not request:
        return ""
    current = request.path
    matched = current.startswith(path) if prefix else current == path
    return mark_safe('aria-current="page"') if matched else ""

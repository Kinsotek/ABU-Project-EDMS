import os
from django import template

register = template.Library()

@register.filter
def basename(value):
    """
    Returns the base name of a file path.
    Usage: {{ document.file.name|basename }}
    """
    if value:
        return os.path.basename(value)
    return value
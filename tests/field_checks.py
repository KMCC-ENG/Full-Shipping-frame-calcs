"""Helpers for exercising decimal text controls and reading the displayed value."""
def numeric_fields(app):
    return [w for w in app.text_input if w.key and w.key.endswith('__text')]


def enter(app, key, value):
    field = app.text_input(key=key+'__text')
    return field.set_value('' if value is None else str(value))


def shown(app, key):
    value = app.text_input(key=key+'__text').value
    return None if value == '' else float(value)

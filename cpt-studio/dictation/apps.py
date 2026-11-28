from django.apps import AppConfig


class DictationConfig(AppConfig):
    """Dictation Studio's app (label `dictation`, tables `dictation_*`). ready() stays empty on purpose (D-DB-18,
    V1-D-11): no system check, no signal handler, no import of a sender. A registered check runs for `manage.py check`,
    `migrate`, the test runner and `run_worker`, so a Dictation check could stop CPT Studio; every refusal of
    Dictation's sits inside its own gate, routes and worker stages instead."""
    name = 'dictation'
    label = 'dictation'
    default_auto_field = 'django.db.models.BigAutoField'
    verbose_name = 'Dictation Studio'

    def ready(self):
        pass

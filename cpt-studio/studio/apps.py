from django.apps import AppConfig
from django.core import checks


class StudioConfig(AppConfig):
    """CPT Studio. Nothing is installed at start but two system checks: the earlier pipeline's legacy-call sentinel went
    with the code it watched (BUILD-SPEC 0: the coding path is Fable's reads, studio.jobs and studio.fable). Release 1
    (F1): with stored-file encryption on, studio.file_crypto.check_files_key refuses `manage.py check` and the worker's
    start without a usable key-encryption key. DA-27: studio.zones.check_zones refuses `manage.py check --deploy` alone,
    the installer's check of a new image, where a time zone cannot be loaded: no worker and no other command stops for
    one, since what prints its times refuses by itself."""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'studio'
    verbose_name = 'CPT Studio'

    def ready(self):
        from . import file_crypto, zones
        checks.register(file_crypto.check_files_key, checks.Tags.security)
        checks.register(zones.check_zones, deploy=True)

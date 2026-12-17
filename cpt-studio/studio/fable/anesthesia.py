"""Rulings R1 and R2 (the owner's D960; docs/foundation/rulings/2026-12-17-cpt-studio-anesthesia.md): the anesthesia
category's slug - the one copy of it the product reads to tell an anesthesia workspace or practice.

Nothing else is here, and the module imports nothing: it is Django-free, so studio.features (anesthesia_for and
mixes_anesthesia, the one reader of an anesthesia workspace) and the specialty check (studio.fable.specialty, which is
Django-free itself, is told the practice's slugs and never its workspace, and keys SUBJECTS' anesthesia row and lists it
by this name) import the same copy. The specialties' enumerations that cannot import it hold their own literal -
settings.SPECIALTY_SLUGS, since settings read no app module (D-X-45), and provision.SPECIALTIES, as every other
specialty's -, and tests/test_features.py holds them equal to it and reads the source of studio/, cptstudio/ and
dictation/ for any other copy (AnesthesiaOneReaderTests)."""

ANESTHESIA = 'anesthesia'

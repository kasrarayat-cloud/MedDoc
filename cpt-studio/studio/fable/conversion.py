"""Release 4.6 (R46-F): the upload formats beside a Word package made into the PDF the coding review reads - old Word
(.doc), RTF and OpenDocument text (.odt) by LibreOffice, photos and scans by studio.fable.pictures - in a bounded child,
exactly where and as a Word file is converted (studio.fable.docx_package.convert_in_child): by the converter service in
production (studio.converter_server, a sealed container: no network, no secret), and in the worker's own child only in
tests and local runs (studio.fable.document.convert_upload). Django-free.

``convert_in_child`` is the one way such a file becomes a PDF, for both. It answers as docx_package.convert_in_child
does, with the same exceptions, so the converter and the worker read every outcome alike: ConversionRefused (the file
is refused; ``code`` says why for a picture - studio.fable.pictures.REFUSALS -, else ''), ConversionBusy,
ConversionFailed (no PDF came of it: the child failed, passed its time or memory limit, or made no PDF) and
ConversionAbandoned (the converter's client left first). The limits are a Word conversion's (CONVERT_SECONDS of wall
clock, CONVERT_MEMORY_BYTES of address-space growth, at most MAX_PDF_BYTES of PDF), so the converter's stop timeout and
the worker's wait for it (document.converter_wait_seconds) hold as they are.

Old Word, RTF and OpenDocument text: in the child, the file's bytes must agree with its format (formats.agrees, as the
upload checked them), then LibreOffice converts it by docx_package's own code - soffice_file: the work folder made here,
a throwaway HOME, TMPDIR and profile (PROFILE_SETTINGS: no link from a document in an untrusted location is followed,
and no location is trusted), an environment built from nothing, its process group told to the parent and killed - told
which import filter to use (LIBREOFFICE_FILTERS), so LibreOffice opens the file as that format or not at all, never as
another its type detection might pick (a spreadsheet, a presentation). The work folder is removed after every run.

KNOWN LIMIT (stated for the refutation, not hidden): what docx_package.safe_package does to a Word package before
LibreOffice sees it - E1's size limits on its parts, E2's removal of external links, field instructions and embedded
objects, release 2's refusals - reads the Word package's own zip and XML and has no counterpart here: an old Word, RTF
or OpenDocument file reaches LibreOffice as uploaded. What bounds such a file is the profile's link block, the forced
import filter, the bounded child and the sealed converter container, which has no network and holds no secret and no
other practice's document; whether LibreOffice follows a link such a file asks it to update while it opens is
LibreOffice's own behaviour, not verified here (no LibreOffice runs in this repository's tests).
"""
from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from .. import bounded
from . import docx_package, formats, pictures
from .docx_package import (CONVERT_MEMORY_BYTES, CONVERT_SECONDS, MAX_PDF_BYTES, WORK_PREFIX, ConversionAbandoned,
                           ConversionBusy, ConversionFailed, ConversionRefused)

__all__ = ('ConversionAbandoned', 'ConversionBusy', 'ConversionFailed', 'ConversionRefused', 'LIBREOFFICE_FILTERS',
           'convert_in_child', 'office_soffice')

# LibreOffice's import filter for each format (its own filter names): Writer's, so a file opens as a text document of
# that format or fails
LIBREOFFICE_FILTERS = {formats.DOC: 'MS Word 97', formats.RTF: 'Rich Text Format', formats.ODT: 'writer8'}


def office_soffice(fmt: str, data: bytes, work) -> bytes:
    """LibreOffice's conversion of ``data`` (a file of ``fmt``, one of formats.OFFICE_FORMATS) in the work folder
    ``work``, inside the bounded child: docx_package.soffice_file, the input named document.<fmt>, with its import
    filter."""
    return docx_package.soffice_file(data, work, name=f'document.{fmt}', infilter=LIBREOFFICE_FILTERS[fmt])


def convert_in_child(data: bytes, fmt: str, *, runner=None, seconds=CONVERT_SECONDS, memory_bytes=CONVERT_MEMORY_BYTES,
                     watch=None) -> bytes:
    """``data`` (a file of ``fmt``, one of formats.FORMATS) as PDF bytes, made in a bounded child of ``seconds`` and
    ``memory_bytes`` (the module's docstring); ``runner(fmt, data, work)`` converts an old Word, RTF or OpenDocument
    file there (default office_soffice); ``watch``: the converter's client connection."""
    if fmt not in formats.FORMATS:
        raise ConversionRefused('a format this does not convert')
    work = None
    try:
        try:
            if fmt in formats.PICTURE_FORMATS:
                answer = bounded.run_bounded(_picture, fmt, data, seconds=seconds, memory_bytes=memory_bytes,
                                             watch=watch)
            else:
                try:
                    work = Path(tempfile.mkdtemp(prefix=WORK_PREFIX))
                except OSError as exc:
                    raise ConversionFailed(f'no work folder could be made ({type(exc).__name__})') from None
                answer = bounded.run_bounded(_office, runner or office_soffice, fmt, data, str(work), seconds=seconds,
                                             memory_bytes=memory_bytes, watch=watch)
        except bounded.Abandoned:
            raise ConversionAbandoned('its client left before it finished') from None
        except bounded.Overrun as exc:
            raise ConversionFailed(f'the conversion passed its {exc.reason} limit') from None
        except ConversionFailed:
            raise
        except Exception as exc:  # noqa: BLE001 - the child's failure is logged by run_bounded
            raise ConversionFailed(type(exc).__name__) from None
    finally:
        if work is not None:
            shutil.rmtree(work, ignore_errors=True)
    if isinstance(answer, tuple) and len(answer) == 4 and answer[0] == 'refused':
        raise ConversionRefused(*answer[1:])
    if not (isinstance(answer, tuple) and len(answer) == 2 and answer[0] == 'pdf'):
        raise ConversionFailed('the conversion produced no PDF')
    pdf = answer[1]
    if not isinstance(pdf, bytes) or not pdf.startswith(b'%PDF-'):
        raise ConversionFailed('the conversion produced no PDF')
    if len(pdf) > MAX_PDF_BYTES:
        raise ConversionFailed('the converted PDF is too large')
    return pdf


def _picture(fmt: str, data: bytes):
    """In the bounded child: ('pdf', the picture's PDF) or ('refused', reason, code, {})."""
    try:
        return ('pdf', pictures.pdf_of(fmt, data))
    except pictures.PictureRefused as exc:
        return ('refused', str(exc), exc.code, {})


def _office(runner, fmt: str, data: bytes, work: str):
    """In the bounded child: ('pdf', what ``runner`` makes of ``data`` in ``work``), or ('refused', reason, '', {}) when
    its bytes are not a file of its format."""
    if not formats.agrees(fmt, data):
        return ('refused', 'its bytes are not a file of its format', '', {})
    return ('pdf', runner(fmt, data, Path(work)))

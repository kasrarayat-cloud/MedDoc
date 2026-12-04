"""Release 3.1 (R4-7; the owner's D469 and D479): the AMA's line - the American Medical Association's trademark and
copyright notice for the CPT® code set - written once, here, and printed from here by every surface that shows CPT®
codes; none holds a copy:

- the customer page, in its footer on every view (templates/studio/index.html), and the operator console, in the frame
  of every page (templates/studio/ops_base.html), through the template tag studio/templatetags/ama_line.py;
- both PDF reports, the draft and the approved, on every page, on a line of its own under the running footer
  (studio.physician_pdf);
- the record bundle: record.json's "notice" and NOTICE.txt beside it; and the practice export: its manifest's "notice",
  each document's record.json and NOTICE.txt, and NOTICE.txt beside the tables (studio.record_bundle);
- the approved report's Excel file (owner direction D437), on every sheet, in the row above its closing marker
  (studio.physician_xlsx), and the state its export.created row records names the line, as a PDF's does.

The words are the front page's (front/quillmd/site/index.html) until the AMA sends its own (the lead's R4-6 (8)). The ®
after "CPT" where it names the code set ("CPT® codes", "CPT® coding summary") is each surface's own wording; "CPT
Studio", the product's name, carries none. AMA_LINE stays one plain string literal on one line: the customer page's dev
preview (ops/dev_preview_server.cjs) reads it from this file as written, so the preview prints what the site prints.
"""

AMA_LINE = 'CPT® is a registered trademark of the American Medical Association. CPT © 2026 American Medical Association. All rights reserved.'

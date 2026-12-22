# CPT Studio - release 5.2: two libraries with a published fix, and a no-swap limit that stays - 2026-12-22

Recorded by the receiving session (6407a8c0) per AGENTS.md. The working record is the lead's decision log (D1296, D1297,
D1298). Every document named here is made up or from the libraries' own public test sets.

## The owner's message, verbatim (2026-12-22)

> yeah i stall fixes as soon as you can dont wait for a long time already told ya never wait for fixing

## What was wrong

- Two advisories were published on 2026-12-22 for libraries CPT Studio has installed. **CVE-2026-150312**: a specially made
  PDF makes pypdf before 7.2.0 use much memory. CPT Studio reads PDFs with pypdf only in a bounded child of the worker
  (768 MiB, 45 s, one at a time), so such a file costs one refused check and nothing else; the fix exists, so it is taken.
  **CVE-2026-112307**: sqlparse before 0.6.1, in an output format Django never asks for.
- Every container was given the same number for memory and for memory + swap. The runtime writes that limit (no swap) into
  the container's cgroup and leaves it out of the container's systemd unit, so the next `daemon-reload` on the host - the
  installer of any other program runs one - lifted it: `memory.swap.max` went back to `max`. A container's memory, with a
  document's words in it, could then be written to the server's swap file, which is not encrypted. The limit was put back
  by hand under a ruled act before most installs since 2026-11-30.

## Rulings

**R52-1 - CPT Studio reads PDFs with pypdf 7.4.2, and both applications take sqlparse 0.6.1.** Measured before it was taken,
through the application's own functions, on 8,097 PDFs. On the 616 that were not built to break a reader, the page check's
facts are the same with both versions on 615, and the last is a file 6.21.4 could not open (7.4.2 says it is encrypted).
Every date found before is found now, alone and with the words before it. Of the 7,481 built to break a reader, 83 pages
that were read are now left unread and 50 the other way; an unread page is said to be unread, and its codes wait for a
person (R51-6). What moved elsewhere is where the plain text breaks its lines and words (pypdf writes it differently since
7.2.0, which its notes do not say), and both of the application's readers fold or skip white space. So no version label
moves: a new one would make every older document read "not checked" for no difference in what was read.

**R52-2 - the older QuillMD application keeps pypdf 6.21.4 for now, by a named exception.** It opens an uploaded PDF in one
place, a worker that may use 512 MiB and 12 s of processor time and can reach no other file and no network, so such a file ends as a refused
document. Its reading rules were proved on 6.21 and it reads text pypdf now writes differently. The exception names that one
advisory in both audits' commands, a test holds the reason (the bounded worker, and that nothing else opens an uploaded PDF),
and it goes when that application takes 7.2.0 or later in a change of its own.

**R52-3 - every container asks for one byte more than its memory as memory + swap.** That number is written into the
systemd unit as well, so a `daemon-reload` puts the same limit back, and the kernel counts swap in whole pages, so it reads
0. The installer's checks accept either number while the cgroup itself reads 0: the release kept for a switch-back carries
the equal one. The database container's limit is set in place, by a ruled act, before release 5.2's install.

**R52-4 - nothing a person sees changes**: no model, request, page, stored record, migration, reference data or setting.

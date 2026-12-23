# CPT Studio: the date of service is the agents' to settle, and release 5.3 is withdrawn (2026-12-23)

**Owner decision, 2026-12-23, about 15:19 UTC, verbatim:** "i thought my agent take care of the dos i dont want to have old rules or
old way coding" ("dos": the date of service). It repeats the owner's D568 and D679, by which a feature, a workflow or a fix is an agent's
read, and code only a small check of what an agent gave.

**DOS-1. No rule for reading a date, or the text around one, is written into the bulk upload any more.** The agents settle a document's
date (ARCHITECTURE.md 5.13): two reads that give the same one, else a third; a person is asked only where that leaves doubt, where no
read finds a usable date, or where a read could not be made. What code does there stays as it is in release 5.2: the date is a real one and not too old or in the future, and
the words an agent quotes stand in the PDF, or it named their page and place.

**DOS-2. A right quote that this check refuses is not a fault to repair with rules.** It happens where a PDF's text runs two cells of a
table into one, "1" and "2/14/2026" into "12/14/2026", or cuts a date in two. The third read is asked then, and a sure answer that sides with one
of the first two settles the date with no person. The cost is one more AI read. A wrong date still needs two of the
reads to make the same mistake: the first two, or the third and one of them. If such a fault ever matters, an agent's read or a better
instruction cures it.

**DOS-3. Release 5.3 is withdrawn.** Pull request #1606 was closed unmerged on 2026-12-23 at 15:20:34 UTC. Nothing of it was installed and nothing is
declared: live stays release 5.2, `092e31de84f3`. Its branch, `fix/cpt-pdf-holes-20261222` at `e3921e8156ee`, stays on GitHub as the record
and is never merged. It had three parts:

- R53-2, rules that parted two numbers in the text the check searches. Of nine reviews eight held it back, each for an ordinary page that it
  read worse than release 5.2. The tenth found one more: `1 | 9 Aug 2025 | 99213`, almost no room between the cells, let "19 Aug 2025" stand;
- R53-1, more rules by which the page check calls a file unread, for files that reviewers built by hand. None moved an ordinary file but six test
  files made with a page missing;
- R53-3, a test of the older application's pypdf exception that runs on every pull request. It stays where it is, in CPT Studio's tests.

The known limits of release 5.2 stand as its ruling and its declaration name them. Where those say that a small change of its own closes them after the
install, this ruling takes that change's place.

'use strict';
// "Copy text" on the practice's signed documents (signed.html): the text exactly as it was signed, to the clipboard.
// The page does not hold it: it is asked for at the press and recorded as read, as the two files are. Any other answer
// (a page to sign in on, say) is never copied. A row's button is hidden until this script shows it, so a page without
// scripts offers the two files alone.
(function signedTexts() {
  const COPIED = 'Copied.';
  const NOT_COPIED = 'Your browser did not allow the copy. Open the PDF or the Word file and copy the text from there.';
  const NOT_READ = 'The text could not be opened, so nothing was copied. Reload the page and try again.';

  async function copy(button) {
    const said = button.nextElementSibling;
    let words = NOT_READ;
    said.textContent = '';
    try {
      const answer = await fetch(button.dataset.copy, { cache: 'no-store' });
      if (answer.ok && answer.headers.get('Content-Type').startsWith('text/plain')) {
        const text = await answer.text();
        words = NOT_COPIED;
        await navigator.clipboard.writeText(text);
        words = COPIED;
      }
    } catch {
      // what could not be done is said beside the button
    }
    said.textContent = words;
  }

  for (const button of document.querySelectorAll('[data-copy]')) {
    button.hidden = false;
    button.addEventListener('click', event => {
      if (event.detail < 2) copy(button);  // a double click is one press: each is a read that is recorded
    });
  }
}());

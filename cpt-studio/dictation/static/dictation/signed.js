'use strict';
// "Copy text" on the practice's signed documents (signed.html): the text exactly as it was signed, to the clipboard.
// The page does not hold it: it is asked for at the press and recorded as read, as the two files are. Any other answer
// (a page to sign in on, say) is never copied. A row's button is hidden until this script shows it, so a page without
// scripts offers the two files alone.
(function signedTexts() {
  const COPIED = 'Copied.';
  const NOT_COPIED = 'Your browser did not allow the copy. Open the PDF or the Word file and copy the text from there.';
  const NOT_READ = 'The text could not be opened, so nothing was copied. Reload the page and try again.';

  // The signed text, as the clipboard takes it.
  async function signed(address) {
    const answer = await fetch(address, { cache: 'no-store' });
    if (!answer.ok || !answer.headers.get('Content-Type').startsWith('text/plain')) throw new Error(NOT_READ);
    return new Blob([await answer.text()], { type: 'text/plain' });
  }

  // The clipboard is asked at the press itself, with the text still to come: Safari lets a page write at no later moment.
  async function copy(button) {
    const said = button.nextElementSibling;
    const text = signed(button.dataset.copy);
    let words = COPIED;
    said.textContent = '';
    try {
      await navigator.clipboard.write([new ClipboardItem({ 'text/plain': text })]);
    } catch {
      words = await text.then(() => NOT_COPIED, () => NOT_READ);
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

'use strict';
// Optional focus only. All conditions and all content remain in the HTML.
const focusBar = document.querySelector('.study-focus');
if (focusBar) {
  focusBar.hidden = false;
  focusBar.addEventListener('click', (event) => {
    const button = event.target.closest('[data-study-focus]');
    if (!button) return;
    const selected = button.dataset.studyFocus;
    focusBar.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b === button)));
    document.querySelectorAll('[data-study-pair]').forEach((cell) => {
      cell.classList.toggle('is-dim', selected !== 'all' && cell.dataset.studyPair !== selected);
    });
  });
}

// Example selection changes only which saved excerpt is displayed.
for (const gallery of document.querySelectorAll('[data-example-gallery]')) {
  const selector = gallery.querySelector('[data-example-choice]');
  if (!selector) continue;
  const show = () => {
    for (const panel of gallery.querySelectorAll('[data-example-panel]')) {
      panel.hidden = panel.dataset.examplePanel !== selector.value;
    }
  };
  selector.addEventListener('change', show);
  show();
}

const menuButton = document.querySelector('#menu-toggle');
menuButton?.addEventListener('click', () => {
  const open = menuButton.getAttribute('aria-expanded') !== 'true';
  menuButton.setAttribute('aria-expanded', String(open));
  document.querySelector('#sidebar').classList.toggle('open', open);
});

try {
  document.documentElement.dataset.theme = localStorage.getItem('study-theme') || 'light';
} catch { /* O tema padrão funciona quando o armazenamento está indisponível. */ }
document.querySelector('#theme-toggle')?.addEventListener('click', () => {
  const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  document.documentElement.dataset.theme = theme;
  try { localStorage.setItem('study-theme', theme); } catch { /* Preferência válida nesta página. */ }
});

const editor = document.querySelector('[data-unsaved-warning]');
if (editor) {
  let changed = false;
  editor.addEventListener('input', () => { changed = true; });
  editor.addEventListener('submit', () => { changed = false; });
  window.addEventListener('beforeunload', event => {
    if (changed) {
      event.preventDefault();
      event.returnValue = '';
    }
  });
  editor.querySelectorAll('.errorlist').forEach(error => {
    const section = error.closest('details');
    if (section) section.open = true;
  });
}

/* Kicsi, függőségmentes formázó. HTML-forrásmód és JS nélküli textarea is van.
   A contenteditable parancsokat minden esetben szerveroldali nh3 szűrés követi. */
'use strict';
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.rich-editor').forEach(editor => {
    const textarea = editor.querySelector('textarea');
    const surface = editor.querySelector('.editor-surface');
    const toolbar = editor.querySelector('.editor-toolbar');
    const sourceButton = toolbar.querySelector('[data-source]');
    let source = false;
    if (textarea.required) { surface.setAttribute('aria-required', 'true'); textarea.required = false; }
    surface.innerHTML = textarea.value;
    surface.contentEditable = 'true';
    surface.hidden = false; toolbar.hidden = false; textarea.hidden = true;
    const sync = () => { if (!source) textarea.value = surface.innerHTML; };
    surface.addEventListener('input', sync);
    // Beillesztéskor csak szöveg kerülhet a DOM-ba, aktív HTML nem.
    surface.addEventListener('paste', event => {
      event.preventDefault();
      document.execCommand('insertText', false, event.clipboardData.getData('text/plain'));
      sync();
    });
    surface.addEventListener('drop', event => event.preventDefault());
    toolbar.addEventListener('mousedown', event => { if (event.target.closest('button')) event.preventDefault(); });
    toolbar.addEventListener('click', event => {
      const button = event.target.closest('button');
      if (!button) return;
      if (button.hasAttribute('data-source')) {
        if (!source) { sync(); source = true; surface.hidden = true; textarea.hidden = false; textarea.focus(); }
        else {
          // A kézzel írt HTML-t soha nem injektáljuk közvetlenül az editorba.
          // Mentéskor a szerver tisztítja; visszaváltáshoz kérjük a mentést.
          window.alert('A HTML-forrás módosítása után mentsd a bejegyzést. Újranyitáskor a biztonságosan tisztított szöveget látod.');
        }
        sourceButton.setAttribute('aria-pressed', String(source)); return;
      }
      if (source) return;
      surface.focus();
      if (button.dataset.command) document.execCommand(button.dataset.command, false);
      if (button.dataset.block) document.execCommand('formatBlock', false, button.dataset.block);
      if (button.hasAttribute('data-link')) {
        const url = window.prompt('Hivatkozás: https://…, http://…, mailto:… vagy /helyi-oldal/');
        if (url && /^(https?:\/\/|mailto:|tel:|\/(?!\/))/i.test(url)) document.execCommand('createLink', false, url);
        else if (url) window.alert('Ezt a hivatkozástípust nem támogatjuk.');
      }
      sync();
    });
    textarea.form?.addEventListener('submit', sync);
  });
});

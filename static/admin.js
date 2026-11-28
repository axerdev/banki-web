'use strict';
// Szándékosan kis szerkesztő: nincs külső CDN vagy API-kulcs.
// A szerver minden mentést külön HTML-tisztítással ellenőriz.
document.querySelectorAll('textarea.rich-source').forEach(source => {
  const toolbar = document.createElement('div');
  toolbar.className = 'rich-toolbar'; toolbar.setAttribute('role','toolbar');
  toolbar.setAttribute('aria-label','Szöveg formázása');
  const editor = document.createElement('div');
  editor.className = 'rich-editor'; editor.contentEditable = 'true';
  editor.setAttribute('role','textbox'); editor.setAttribute('aria-multiline','true');
  editor.setAttribute('aria-label','Bejegyzés szövege');
  const parsed = new DOMParser().parseFromString(source.value, 'text/html');
  const allowed = new Set(['P','BR','STRONG','B','EM','I','UL','OL','LI','H2','H3','BLOCKQUOTE','A']);
  function clean(root) {
    [...root.children].forEach(element => {
      clean(element);
      if (!allowed.has(element.tagName)) { element.replaceWith(...element.childNodes); return; }
      [...element.attributes].forEach(attr => {
        if (!(element.tagName==='A' && ['href','title'].includes(attr.name))) element.removeAttribute(attr.name);
      });
      if (element.tagName==='A' && !/^(https?:|mailto:|tel:|\/[^/]|#)/i.test(element.getAttribute('href')||'')) element.removeAttribute('href');
    });
  }
  clean(parsed.body); editor.replaceChildren(...parsed.body.childNodes);
  let selection = null;
  editor.addEventListener('keyup', saveSelection);
  editor.addEventListener('mouseup', saveSelection);
  function saveSelection() {
    const selected = window.getSelection();
    if (selected.rangeCount && editor.contains(selected.anchorNode)) selection = selected.getRangeAt(0).cloneRange();
  }
  const commands = [['Félkövér','bold'],['Dőlt','italic'],['Címsor','formatBlock','h2'],
    ['Bekezdés','formatBlock','p'],['Felsorolás','insertUnorderedList'],['Számozás','insertOrderedList'],
    ['Link','createLink'],['Link törlése','unlink'],['Formázás törlése','removeFormat']];
  commands.forEach(([label,command,value]) => {
    const button = document.createElement('button'); button.type='button'; button.textContent=label;
    button.addEventListener('mousedown', event => event.preventDefault());
    button.addEventListener('click', () => {
      editor.focus();
      if (selection) { const s=window.getSelection(); s.removeAllRanges(); s.addRange(selection); }
      if (command==='createLink') {
        value=window.prompt('Hivatkozás címe (https://…, mailto:… vagy /helyi-oldal/):','https://');
        if (!value) return;
        if (!/^(https?:\/\/|mailto:|tel:|\/[^/]|#)/i.test(value)) { window.alert('Érvényes hivatkozást adj meg.'); return; }
      }
      document.execCommand(command,false,value||null);
      saveSelection(); source.value=editor.innerHTML;
    }); toolbar.append(button);
  });
  source.before(toolbar,editor); source.hidden=true; source.required=false;
  editor.addEventListener('input',()=>{source.value=editor.innerHTML;});
  editor.addEventListener('paste',event=>{
    event.preventDefault(); document.execCommand('insertText',false,event.clipboardData.getData('text/plain'));
    source.value=editor.innerHTML;
  });
  source.form.addEventListener('submit',()=>{source.value=editor.innerHTML;});
});
document.querySelectorAll('input[type=file]').forEach(input=>{
  input.accept = input.name==='pdf' ? '.pdf' : '.jpg,.jpeg,.png';
  const hint=document.createElement('p'); hint.className='file-drop-hint';
  hint.textContent = input.name==='pdf' ? 'PDF, legfeljebb 50 MB és 400 oldal. Húzd ide a fájlt, vagy kattints a tallózáshoz.' : 'Húzd ide a képet, vagy kattints a tallózáshoz (JPG, PNG, legfeljebb 20 MB/kép).';
  input.after(hint);
  input.addEventListener('dragover',event=>{event.preventDefault();input.classList.add('drag-active');});
  input.addEventListener('dragleave',()=>input.classList.remove('drag-active'));
  input.addEventListener('drop',event=>{
    event.preventDefault();input.classList.remove('drag-active');
    const files=[...event.dataTransfer.files];
    if(!input.multiple && files.length>1){window.alert('Ebbe a mezőbe egy fájlt válassz.');return;}
    const dt=new DataTransfer();files.forEach(file=>dt.items.add(file));input.files=dt.files;
    input.dispatchEvent(new Event('change'));
  });
});

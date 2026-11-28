'use strict';
const toggle = document.querySelector('.menu-toggle');
const navigation = document.querySelector('#navigation');
toggle?.addEventListener('click', () => {
  const expanded = toggle.getAttribute('aria-expanded') !== 'true';
  toggle.setAttribute('aria-expanded', String(expanded));
  navigation.classList.toggle('open', expanded);
});

// Teljes felbontású kép, korlátozott nagyítás, egér- és érintéses mozgatás.
const dialog = document.querySelector('#image-viewer');
const image = document.querySelector('#viewer-image');
const stage = document.querySelector('.image-stage');
let zoom = 1, x = 0, y = 0, origin = null, opener = null;
const pointers = new Map();
let pinch = null;
function draw() {
  image.style.transform = `translate(${x}px, ${y}px) scale(${zoom})`;
}
function setZoom(value) {
  zoom = Math.max(1, Math.min(12, value));
  if (zoom === 1) { x = 0; y = 0; }
  draw();
}
function reset() { zoom = 1; x = 0; y = 0; draw(); }
document.querySelectorAll('[data-image]').forEach(link => link.addEventListener('click', event => {
  if (!dialog?.showModal) return;
  event.preventDefault();
  opener = link;
  image.src = link.href;
  image.alt = link.dataset.caption || '';
  document.querySelector('#image-caption').textContent = image.alt;
  reset();
  dialog.showModal();
  document.body.style.overflow = 'hidden';
}));
dialog?.querySelector('[data-close]').addEventListener('click', () => dialog.close());
dialog?.addEventListener('close', () => {
  document.body.style.overflow = '';
  pointers.clear(); pinch = null; origin = null;
  opener?.focus();
});
dialog?.querySelectorAll('[data-zoom]').forEach(button => button.addEventListener('click', () => {
  if (button.dataset.zoom === 'reset') reset();
  else setZoom(zoom * (button.dataset.zoom === 'in' ? 1.35 : 1 / 1.35));
}));
stage?.addEventListener('wheel', event => {
  event.preventDefault(); setZoom(zoom * (event.deltaY < 0 ? 1.15 : 1 / 1.15));
}, { passive: false });
stage?.addEventListener('pointerdown', event => {
  pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
  stage.setPointerCapture(event.pointerId);
  origin = { clientX: event.clientX, clientY: event.clientY, x, y };
  if (pointers.size === 2) {
    const [a,b] = [...pointers.values()];
    pinch = { distance: Math.hypot(a.x-b.x,a.y-b.y), zoom };
  }
});
stage?.addEventListener('pointermove', event => {
  if (!pointers.has(event.pointerId)) return;
  pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
  if (pointers.size === 2 && pinch) {
    const [a,b] = [...pointers.values()];
    setZoom(pinch.zoom * Math.hypot(a.x-b.x,a.y-b.y) / Math.max(1,pinch.distance));
  } else if (origin) {
    x = origin.x + event.clientX - origin.clientX;
    y = origin.y + event.clientY - origin.clientY;
    draw();
  }
});
function pointerEnd(event) {
  pointers.delete(event.pointerId); pinch = null;
  const remaining = [...pointers.values()][0];
  origin = remaining ? { clientX: remaining.x, clientY: remaining.y, x, y } : null;
}
stage?.addEventListener('pointerup', pointerEnd);
stage?.addEventListener('pointercancel', pointerEnd);
image?.addEventListener('dragstart', event => event.preventDefault());
dialog?.addEventListener('keydown', event => {
  if (['+','=','-','ArrowLeft','ArrowRight','ArrowUp','ArrowDown','0'].includes(event.key)) {
    event.preventDefault();
    if (['+','='].includes(event.key)) setZoom(zoom*1.35);
    else if (event.key === '-') setZoom(zoom/1.35);
    else if (event.key === '0') reset();
    else { x += event.key==='ArrowLeft'?50:event.key==='ArrowRight'?-50:0;
      y += event.key==='ArrowUp'?50:event.key==='ArrowDown'?-50:0; draw(); }
  }
});

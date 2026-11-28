const root=document.querySelector('#book-viewer');
if(root){
  const status=document.querySelector('#book-status');
  const canvas=document.querySelector('#book-canvas');
  const pageInput=document.querySelector('#book-page');
  const previous=document.querySelector('#book-prev');
  const next=document.querySelector('#book-next');
  const plus=document.querySelector('#book-plus');
  const minus=document.querySelector('#book-minus');
  let pdf=null,pageNumber=1,scale=1,renderTask=null,generation=0;
  async function render(){
    const current=++generation;
    if(renderTask){renderTask.cancel();try{await renderTask.promise;}catch{} renderTask=null;}
    status.textContent='Oldal betöltése…';
    try{
      const page=await pdf.getPage(pageNumber);
      if(current!==generation)return;
      const viewport=page.getViewport({scale:1});
      const available=Math.max(260,root.clientWidth-60);
      const cssScale=Math.min(available/viewport.width,1.5)*scale;
      const ratio=Math.min(window.devicePixelRatio||1,2);
      const display=page.getViewport({scale:cssScale});
      const pixels=page.getViewport({scale:cssScale*ratio});
      canvas.width=Math.floor(pixels.width);canvas.height=Math.floor(pixels.height);
      canvas.style.width=`${Math.floor(display.width)}px`;canvas.style.height=`${Math.floor(display.height)}px`;
      renderTask=page.render({canvasContext:canvas.getContext('2d'),viewport:pixels});
      await renderTask.promise;
      if(current!==generation)return;
      pageInput.value=pageNumber;previous.disabled=pageNumber<=1;next.disabled=pageNumber>=pdf.numPages;
      plus.disabled=scale>=2.5;minus.disabled=scale<=.5;
      status.textContent=`${pageNumber}. oldal / ${pdf.numPages}`;
      const text=await page.getTextContent();
      if(current===generation)document.querySelector('#book-text-content').textContent=text.items.map(x=>x.str+(x.hasEOL?'\n':' ')).join('')||'Ehhez a szkennelt oldalhoz nem tartozik kijelölhető szöveg.';
    }catch(error){if(error.name!=='RenderingCancelledException')status.textContent='Az oldal nem tölthető be. A könyvet a lenti gombbal PDF-ben is letöltheted.';}
  }
  previous.addEventListener('click',()=>{if(pageNumber>1){pageNumber--;render();}});
  next.addEventListener('click',()=>{if(pageNumber<pdf.numPages){pageNumber++;render();}});
  pageInput.addEventListener('change',()=>{const n=Number.parseInt(pageInput.value,10);pageNumber=Math.max(1,Math.min(pdf.numPages,Number.isFinite(n)?n:1));render();});
  plus.addEventListener('click',()=>{scale=Math.min(2.5,scale+.25);render();});
  minus.addEventListener('click',()=>{scale=Math.max(.5,scale-.25);render();});
  const fullscreen=document.querySelector('#book-full');
  if(!root.requestFullscreen)fullscreen.hidden=true;
  fullscreen.addEventListener('click',async()=>{
    try{if(document.fullscreenElement)await document.exitFullscreen();else await root.requestFullscreen();}catch{status.textContent='A böngésző nem engedélyezte a teljes képernyőt.';}
  });
  let resizeTimer;window.addEventListener('resize',()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(()=>{if(pdf)render();},150);});
  document.addEventListener('fullscreenchange',()=>{fullscreen.textContent=document.fullscreenElement?'Kilépés a teljes képernyőből':'Teljes képernyő';if(pdf)render();});
  root.addEventListener('keydown',event=>{
    if(event.target.matches('input'))return;
    if(event.key==='ArrowRight'){event.preventDefault();next.click();}
    if(event.key==='ArrowLeft'){event.preventDefault();previous.click();}
  });
  try{
    const pdfjs=await import('./vendor/pdfjs/build/pdf.mjs');
    pdfjs.GlobalWorkerOptions.workerSrc=new URL('./vendor/pdfjs/build/pdf.worker.mjs',import.meta.url).href;
    const base=new URL('./vendor/pdfjs/',import.meta.url).href;
    pdf=await pdfjs.getDocument({url:root.dataset.url,isEvalSupported:false,enableXfa:false,
      cMapUrl:base+'cmaps/',cMapPacked:true,standardFontDataUrl:base+'standard_fonts/',
      wasmUrl:base+'wasm/',useWasm:false}).promise;
    document.querySelector('#book-count').textContent=pdf.numPages;pageInput.max=pdf.numPages;
    pageInput.disabled=false;plus.disabled=false;minus.disabled=false;
    await render();
  }catch{status.textContent='A könyvnézegető nem érhető el. A PDF-et a lenti gombbal letöltheted.';}
}

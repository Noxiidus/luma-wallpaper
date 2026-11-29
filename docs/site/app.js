const views = {
  layers: {src:'images/scene-builder.png',alt:"Luma's scene builder with an independent Nezuko layer and position and scale controls",caption:'Move and resize the character independently. The forest stays exactly where you put it.'},
  three: {src:'studio-3d.png',alt:'Orbital garden in the 3D editor, with a floating sculpture, lights, shadows, and editable objects',caption:'Build with real geometry, editable lighting, shadows, materials, and camera motion.'},
  desktop: {src:'images/crimson-sakura-desktop.png',alt:'Crimson Sakura live wallpaper on a Zorin Linux desktop with Luma open',caption:'An animated scene on a real desktop. Close the editor and let the atmosphere stay.'}
};
const tabs = [...document.querySelectorAll('[data-view]')];
const galleryImage = document.querySelector('#gallery-image');
const panel = document.querySelector('#gallery-panel');
function selectView(tab) {
  const view=views[tab.dataset.view];
  for(const item of tabs){const selected=item===tab;item.setAttribute('aria-selected',String(selected));item.tabIndex=selected?0:-1;}
  galleryImage.src=view.src;galleryImage.alt=view.alt;
  document.querySelector('#gallery-caption').textContent=view.caption;
  panel.setAttribute('aria-labelledby',tab.id);
}
for(const tab of tabs){
  tab.addEventListener('click',()=>selectView(tab));
  tab.addEventListener('keydown',event=>{
    let index=tabs.indexOf(tab);
    if(event.key==='ArrowRight')index=(index+1)%tabs.length;
    else if(event.key==='ArrowLeft')index=(index+tabs.length-1)%tabs.length;
    else if(event.key==='Home')index=0;
    else if(event.key==='End')index=tabs.length-1;
    else return;
    event.preventDefault();selectView(tabs[index]);tabs[index].focus();
  });
}
const dialog=document.querySelector('#image-dialog');
document.querySelector('#expand-image').addEventListener('click',()=>{
  const expanded=document.querySelector('#expanded-image');expanded.src=galleryImage.src;expanded.alt=galleryImage.alt;dialog.showModal();
});
document.querySelector('#close-image').addEventListener('click',()=>dialog.close());
dialog.addEventListener('click',event=>{if(event.target===dialog)dialog.close();});
let statusTimer;
for(const button of document.querySelectorAll('[data-copy]'))button.addEventListener('click',async()=>{
  const source=document.getElementById(button.dataset.copy);const status=document.querySelector('#copy-status');
  try{await navigator.clipboard.writeText(source.textContent.trim());status.textContent='Copied to clipboard.';}
  catch{const range=document.createRange();range.selectNodeContents(source);const selection=window.getSelection();selection.removeAllRanges();selection.addRange(range);status.textContent='Text selected. Press Ctrl+C (or Command+C) to copy.';}
  clearTimeout(statusTimer);statusTimer=setTimeout(()=>{status.textContent='';},4000);
});

import './three-renderer.js';
import './renderer.js';
const canvas=document.querySelector('canvas');
window.player=new SceneRenderer(canvas);
player.onError=message=>{console.error(message);document.querySelector('#error').textContent=message;};
function resize(){canvas.width=Math.round(innerWidth*devicePixelRatio);canvas.height=Math.round(innerHeight*devicePixelRatio);player.draw();}
window.addEventListener('resize',resize);resize();
window.configure=(scene,assets,fps,paused)=>{document.querySelector('#error').textContent='';player.assetBase=assets;player.fps=fps;player.setScene(scene);player.setPlaying(!paused);};

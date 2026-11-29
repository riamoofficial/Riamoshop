if('serviceWorker' in navigator)navigator.serviceWorker.register('sw.js');
var dp;
window.addEventListener('beforeinstallprompt',function(e){e.preventDefault();dp=e;
var b=document.createElement('button');b.textContent='📲 Installer l’appli';
b.style.cssText='position:fixed;left:14px;bottom:14px;z-index:6;padding:12px 16px;border:0;border-radius:30px;font-weight:600;background:var(--gold);color:var(--on-gold)';
b.onclick=function(){dp.prompt();b.remove()};document.body.appendChild(b)});

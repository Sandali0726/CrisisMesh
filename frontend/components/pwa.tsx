'use client';

import {useEffect,useState} from 'react';

type InstallPrompt=Event&{prompt:()=>Promise<void>;userChoice:Promise<{outcome:'accepted'|'dismissed'}>};

export function Pwa(){
  const [online,setOnline]=useState(true);
  const [installPrompt,setInstallPrompt]=useState<InstallPrompt|null>(null);
  useEffect(()=>{
    const update=()=>setOnline(navigator.onLine);
    const install=(event:Event)=>{event.preventDefault();setInstallPrompt(event as InstallPrompt)};
    update();
    window.addEventListener('online',update);
    window.addEventListener('offline',update);
    window.addEventListener('beforeinstallprompt',install);
    if(process.env.NODE_ENV==='production'&&'serviceWorker' in navigator)void navigator.serviceWorker.register('/sw.js').catch(()=>{});
    return()=>{window.removeEventListener('online',update);window.removeEventListener('offline',update);window.removeEventListener('beforeinstallprompt',install)};
  },[]);
  async function install(){if(!installPrompt)return;await installPrompt.prompt();await installPrompt.userChoice;setInstallPrompt(null)}
  return <>{!online&&<div role="status" className="border-b border-amber-200 bg-amber-100 p-3 text-center text-sm font-bold text-amber-950">Offline — reports and operational actions cannot be submitted.</div>}{installPrompt&&<div className="fixed inset-x-3 bottom-24 z-50 flex items-center justify-between gap-3 rounded-2xl bg-ink p-4 text-white shadow-lift md:bottom-5 md:left-auto md:max-w-sm"><div><p className="text-sm font-black">Install CrisisMesh</p><p className="mt-1 text-xs text-slate-300">Keep emergency reporting one tap away.</p></div><button className="rounded-xl bg-primary px-3 py-2 text-xs font-black" onClick={()=>void install()}>Install</button></div>}</>;
}

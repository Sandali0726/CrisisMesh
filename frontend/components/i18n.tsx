'use client';

import {createContext,useContext,useEffect,useState,type ReactNode} from 'react';
import en from '@/messages/en.json';
import si from '@/messages/si.json';
import ta from '@/messages/ta.json';

const dictionaries={en,si,ta};
type Lang=keyof typeof dictionaries;
export type Key=keyof typeof en;
const C=createContext({lang:'en' as Lang,setLang:(_v:Lang)=>{},t:(k:Key)=>en[k]});

export function I18n({children}:{children:ReactNode}){
  const [lang,set]=useState<Lang>('en');
  useEffect(()=>{const v=localStorage.getItem('cm-lang');if(v==='en'||v==='si'||v==='ta')set(v)},[]);
  useEffect(()=>{document.documentElement.lang=lang},[lang]);
  return <C.Provider value={{lang,setLang:v=>{set(v);localStorage.setItem('cm-lang',v)},t:k=>dictionaries[lang][k]}}>{children}</C.Provider>;
}

export const useI18n=()=>useContext(C);

export function LanguageSwitcher(){
  const {lang,setLang}=useI18n();
  const languageNames={en:'English',si:'සිංහල',ta:'தமிழ்'};
  return <select className="!rounded-lg !border-line !px-2 !py-2 text-xs font-bold" aria-label="Language" value={lang} onChange={e=>setLang(e.target.value as Lang)}>
    <option value="en">{languageNames.en}</option>
    <option value="si">{languageNames.si}</option>
    <option value="ta">{languageNames.ta}</option>
  </select>;
}

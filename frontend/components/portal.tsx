'use client';

import Link from 'next/link';
import {usePathname,useRouter} from 'next/navigation';
import {useEffect,useState,type ReactNode} from 'react';
import {useAuth} from './auth';
import {LanguageSwitcher,useI18n,type Key} from './i18n';
import {allowed,homes,type Role} from '@/lib/roles';
import {Button,ErrorState,Icon} from './ui';

const nav:Record<Role,[Key,string][]>={
  citizen:[['home',''],['newReport','report/new'],['myReports','reports']],
  coordinator:[['home',''],['reports','reports'],['incidents','incidents'],['resources','resources'],['allocations','allocations'],['assignments','assignments'],['simulations','simulations']],
  responder:[['assignments','']],
  admin:[['users','users'],['audit','audit-logs']]
};
const roleCopy:Record<Role,Key>={citizen:'communityReporting',coordinator:'emergencyOperations',responder:'fieldResponse',admin:'systemAdministration'};
const mobileIcons:Record<string,'home'|'plus'|'clipboard'|'box'>={home:'home',newReport:'plus',myReports:'clipboard',reports:'clipboard',incidents:'box',resources:'box',allocations:'box',assignments:'clipboard',simulations:'box',users:'box',audit:'box'};

function MobileNav({role,path,t}:{role:Role;path:string;t:(key:Key)=>string}){
  const links=nav[role].slice(0,3);
  return <nav className="mobile-nav" aria-label={t('openNavigation')}>
    {links.map(([key,segment],index)=>{const href=homes[role]+(segment?'/'+segment:'');const active=path===href||(segment&&path.startsWith(href+'/'));return <Link key={key} href={href} className={`mobile-nav-link ${active?'mobile-nav-link-active':''} ${role==='citizen'&&index===1?'!overflow-visible':''}`}>
      {role==='citizen'&&index===1?<span className="mobile-fab"><Icon name="plus" className="h-6 w-6"/></span>:<Icon name={mobileIcons[key]??'box'} className="h-5 w-5"/>}<span>{t(key)}</span>
    </Link>})}
  </nav>;
}

export function Portal({role,children}:{role:Role;children:ReactNode}){
  const auth=useAuth();
  const {t}=useI18n();
  const router=useRouter();
  const path=usePathname();
  const [error,setError]=useState('');
  const [open,setOpen]=useState(false);
  useEffect(()=>{if(auth.phase==='anonymous')router.replace('/login')},[auth.phase,router]);
  if(auth.phase==='loading'||auth.phase==='anonymous')return <div className="grid min-h-screen place-items-center bg-surface p-6"><div className="text-center"><div className="mx-auto mb-3 h-10 w-10 animate-pulse rounded-2xl bg-primary/15"/><p className="text-sm text-muted">{t('loading')}</p></div></div>;
  if(auth.phase==='error')return <main className="mx-auto max-w-md space-y-4 p-6"><ErrorState message={auth.message}/><Button onClick={auth.retry}>{t('retry')}</Button></main>;
  if(!auth.principal||!allowed(auth.principal.role,role))return <main className="mx-auto max-w-lg p-6"><ErrorState message={t('denied')}/>{auth.principal&&<Link className="mt-4 inline-flex text-sm font-bold text-primary" href={homes[auth.principal.role]}>{t('returnWorkspace')} <Icon name="arrow" className="ml-2"/></Link>}</main>;
  const links=nav[role];
  return <div className="min-h-screen bg-surface"><a href="#content" className="sr-only focus:not-sr-only">{t('skipToContent')}</a>
    <header className="sticky top-0 z-30 border-b border-line bg-white/95 backdrop-blur"><div className="flex h-[72px] items-center gap-3 px-4 md:px-8"><button className="btn-quiet md:hidden" aria-label={t('openNavigation')} onClick={()=>setOpen(v=>!v)}><Icon name="menu"/></button><Link href={homes[role]} className="flex items-center gap-3"><span className="grid h-10 w-10 place-items-center rounded-xl bg-primary text-sm font-black text-white shadow-sm">CM</span><span className="hidden sm:block"><span className="block text-[15px] font-black tracking-tight text-ink">CrisisMesh</span><span className="block text-[10px] font-bold uppercase tracking-[.14em] text-muted">{t('responseNetwork')}</span></span></Link><div className="ml-auto flex items-center gap-2"><span className="hidden text-right sm:block"><span className="block text-xs font-bold text-ink">{t('teamMember')}</span><span className="block text-[11px] capitalize text-muted">{t(roleCopy[role])} · {auth.principal.id.slice(0,8)}</span></span><LanguageSwitcher/><button className="btn-secondary hidden !px-3 !py-2 sm:inline-flex" onClick={()=>void auth.logout().catch(e=>setError(e.message))}>{t('logout')}</button></div></div></header>
    <div className="mx-auto flex max-w-[1600px]">
      <aside className={`${open?'block':'hidden'} fixed inset-x-0 top-[72px] z-20 border-b border-line bg-white p-4 md:static md:block md:min-h-[calc(100vh-72px)] md:w-[248px] md:shrink-0 md:border-b-0 md:border-r md:bg-transparent md:p-5`}><div className="mb-5 rounded-[1.35rem] bg-ink p-4 text-white shadow-soft"><p className="eyebrow !text-red-200">{t(roleCopy[role])}</p><p className="mt-2 text-sm leading-5 text-slate-200">{t('workspaceHint')}</p></div><nav aria-label="Portal navigation" className="grid gap-1">{links.map(([k,s])=>{const href=homes[role]+(s?'/'+s:'');const active=path===href||(s&&path.startsWith(href+'/'));return <Link key={k} href={href} onClick={()=>setOpen(false)} aria-current={active?'page':undefined} className={`group flex items-center justify-between rounded-xl px-3 py-3 text-sm font-bold transition ${active?'bg-red-50 text-primary':'text-muted hover:bg-white hover:text-ink'}`}><span>{t(k)}</span>{active&&<span className="h-1.5 w-1.5 rounded-full bg-primary"/>}</Link>})}</nav><div className="mt-8 hidden rounded-2xl border border-line bg-white p-4 text-xs leading-5 text-muted md:block"><p className="font-bold text-ink">{t('humanApprovalRequired')}</p><p className="mt-1">{t('humanApprovalBody')}</p></div></aside>
      <main id="content" className="safe-bottom min-w-0 flex-1 p-4 md:p-8 lg:p-10">{error&&<div className="mb-5"><ErrorState message={error}/></div>}{children}</main>
    </div>
    <MobileNav role={role} path={path} t={t}/>
  </div>;
}

export function ModulePage({title}:{title:Key}){const {t}=useI18n();return <section className="mx-auto max-w-6xl space-y-6"><div><p className="eyebrow">{t('operationsWorkspace')}</p><h1 className="page-title mt-2">{t(title)}</h1><p className="page-subtitle">{t('workspaceDescription')}</p></div><div className="panel p-8 md:p-12"><div className="mx-auto max-w-xl text-center"><div className="mx-auto grid h-14 w-14 place-items-center rounded-2xl bg-red-50 text-primary"><Icon name="box" className="h-7 w-7"/></div><h2 className="mt-5 text-xl font-bold text-ink">{t('workspaceConnection')}</h2><p className="mt-2 text-sm leading-6 text-muted">{t('pending')}. {t('workspaceDescription')}</p><div className="mt-6 flex flex-wrap justify-center gap-3"><Link href="/command" className="btn-primary">{t('backToCommand')} <Icon name="arrow"/></Link><Link href="/command/allocations" className="btn-secondary">{t('reviewAllocations')}</Link></div></div></div></section>}

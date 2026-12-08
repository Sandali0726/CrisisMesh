import IncidentDetail from '@/features/coordination/IncidentDetail';
export default async function Page({params}:{params:Promise<{id:string}>}){return <IncidentDetail id={(await params).id}/>}

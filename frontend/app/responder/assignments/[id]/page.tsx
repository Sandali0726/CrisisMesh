import Assignments from '@/features/coordination/Assignments';
export default async function Page({params}:{params:Promise<{id:string}>}){return <Assignments responder id={(await params).id}/>}

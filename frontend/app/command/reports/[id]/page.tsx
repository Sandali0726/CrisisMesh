import {ReportEvidence} from '@/features/intelligence/Intelligence';export default async function Page({params}:{params:Promise<{id:string}>}){return <ReportEvidence id={(await params).id}/>}

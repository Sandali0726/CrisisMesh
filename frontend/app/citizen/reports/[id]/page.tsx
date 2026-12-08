import {ReportDetail} from '@/features/reports/ReportViews';export default async function Page({params}:{params:Promise<{id:string}>}){return <ReportDetail id={(await params).id}/>}

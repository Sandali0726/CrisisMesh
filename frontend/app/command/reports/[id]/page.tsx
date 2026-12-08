import {CoordinatorReportDetail} from '@/features/coordination/ReportInbox';
export default async function Page({params}:{params:Promise<{id:string}>}){return <CoordinatorReportDetail id={(await params).id}/>}

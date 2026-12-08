import {AllocationDetail} from '@/features/optimization/Optimization';
export default async function Page({params}:{params:Promise<{id:string}>}){return <AllocationDetail id={(await params).id}/>}

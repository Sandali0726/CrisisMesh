import {SimulationDetail} from '@/features/optimization/Optimization';
export default async function Page({params}:{params:Promise<{id:string}>}){return <SimulationDetail id={(await params).id}/>}

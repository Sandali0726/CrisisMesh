import {IncidentReview} from '@/features/intelligence/Intelligence';export default async function Page({params}:{params:Promise<{id:string}>}){return <IncidentReview id={(await params).id}/>}

export interface Article { name:string; text:string }
export const lengthBands=['<500','500–999','1000–1499','1500–1999','2000–2499','≥2500']
export const lengthBand=(size:number)=>Math.min(lengthBands.length-1,Math.floor(size/500))
interface Group {id:number;name:string;keywords:string[];extracts:{file:string;text:string}[];size:number}
export interface Row {
  FileName:string; Document:string; Category?:string|null; Summary?:string; SummaryMethod?:string
  Keywords?:string[]; Entities?:{type:string;text:string;count:number}[]
  Cluster?:Group; Topic?:Group; Tokens?:string[]
  Related?:{file:string;score:number}[]
  SummarySpans?:[number,number][]
  Sentiment?:{label:string;score:number;terms:Record<string,number>}
}
export interface Batch {rows:Row[]; notices:string[]}
export interface Models {
  available:boolean;methods:string[];default:string;weight:number;demoSize:number
}
export const tasks:Record<string,string>={Category:'新闻分类',Keywords:'关键词',Summary:'自动摘要',
  Entities:'实体候选',Sentiment:'情感估计',Tokens:'中文分词',Topic:'NMF 话题',Cluster:'K-means 聚类',Related:'相似新闻'}
export async function request<T>(path:string,body?:object):Promise<T>{
  const result=await fetch('/api/'+path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})
  if(!result.ok){
    const msg=(await result.json().catch(()=>({}))).detail
    throw Error(typeof msg==='string'?msg:'请求失败，请检查输入、参数范围和服务窗口。')
  }
  return result.json()
}

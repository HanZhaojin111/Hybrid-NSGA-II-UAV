import {create} from 'zustand';
export const API='/api';
export async function api(path:string,options?:RequestInit){const r=await fetch(API+path,options);const d=await r.json();if(!r.ok)throw Error(d.error?.message||JSON.stringify(d));return d;}
export const post=(path:string,data:any)=>api(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
export const names={distance:'距离优先',energy:'能耗优先',risk:'安全优先',compromise:'综合折中'};
export const sourceName=(s:string)=>({imported_verified_simulation:'外部导入 · 已复核仿真',historical_algorithm_comparison:'历史五算法单次前沿对照',historical_precomputed:'历史预计算演示',historical_experiment_union:'正式历史实验 · 多算法并集',live_computation:'当前在线计算',user_history_cache:'用户历史结果缓存'}[s]||s||'尚未规划');
export const num=(n:any,d=2)=>n==null?'—':Number(n).toLocaleString('zh-CN',{maximumFractionDigits:d,minimumFractionDigits:d});
export function download(name:string,value:any){const b=new Blob([typeof value==='string'?value:JSON.stringify(value,null,2)],{type:'application/json;charset=utf-8'});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000);}
export const useMission=create<any>((set,get)=>({page:location.hash.slice(1)||'dashboard',env:null,archive:null,sid:'',job:null,notice:'',time:0,playing:false,speed:5,view:'3d',layers:{buildings:true,safety:false,wind:false,risk:true,targets:true,path:true},
 navigate:(page:string)=>{location.hash=page;set({page,playing:false});},
 load:(env:any,archive:any)=>set({env,archive,routeInvalidated:false,sid:archive?.recommended_solutions?.compromise||archive?.pareto_solutions?.[0]?.solution_id||'',time:0,playing:false,job:null}),
 select:(sid:string)=>set({sid,time:0,playing:false}),
 update:(value:any)=>set(value),
 toast:(notice:string)=>{set({notice});setTimeout(()=>{if(get().notice===notice)set({notice:''});},7000);}
}));
window.addEventListener('hashchange',()=>useMission.setState({page:location.hash.slice(1)||'dashboard',playing:false}));
export function selected(){const s=useMission.getState();return s.archive?.pareto_solutions?.find((p:any)=>p.solution_id===s.sid);}
export function atTime(solution:any,t:number){
 const p=solution?.trajectory;if(!p?.length)return null;
 let i=p.findIndex((p:any)=>p.t_s>=t);if(i<0)i=p.length-1;if(i===0)return {...p[0],angle:0};
 const a=p[i-1],b=p[i],u=Math.max(0,Math.min(1,(t-a.t_s)/(b.t_s-a.t_s)));
 return {x_m:a.x_m+(b.x_m-a.x_m)*u,y_m:a.y_m+(b.y_m-a.y_m)*u,angle:Math.atan2(b.y_m-a.y_m,b.x_m-a.x_m)};
}
export function sampleAt(samples:any[],t:number){if(!samples?.length)return null;let i=samples.findIndex(p=>p.t_s>t);if(i<0)return samples[samples.length-1];if(i===0)return samples[0];const a=samples[i-1],b=samples[i],u=(t-a.t_s)/(b.t_s-a.t_s);return {distance:a.distance+(b.distance-a.distance)*u,energy:a.energy+(b.energy-a.energy)*u,risk:a.risk+(b.risk-a.risk)*u,wind:a.wind};}

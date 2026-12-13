import React,{memo,useMemo} from 'react';
import {Charts} from './Lab';
import {Panel} from './ui';
const StaticChart=memo(Charts);
function Curve({samples,capacity,kind,label,time,duration}:any){
 const data=useMemo(()=>[{type:'scatter',mode:'lines',name:label,x:samples?.map((p:any)=>p.t_s)||[],y:samples?.map((p:any)=>kind==='battery'?capacity-p.energy:p[kind])||[],line:{color:'#36cdeb',shape:'linear'}}],[samples,capacity,kind,label]);
 const layout=useMemo(()=>({xaxis:{title:'模拟时间 / s'},yaxis:{title:label},margin:{l:55,r:20,t:24,b:45}}),[label]);
 return <div style={{position:'relative'}}><StaticChart height={240} data={data} layout={layout}/><div aria-hidden="true" style={{position:'absolute',left:55,right:20,top:24,bottom:45,pointerEvents:'none'}}><span style={{position:'absolute',left:`${Math.min(100,Math.max(0,duration?time/duration*100:0))}%`,top:0,bottom:0,borderLeft:'1px solid #edb76a'}}/></div></div>;
}
export default memo(function Telemetry({detail,capacity,time,duration}:any){return <Panel title="真实积分遥测曲线" subtitle="游标与模拟时间同步；完整积分采样保留"><div className="two-cols">{[['distance','累计距离 / m'],['energy','累计能耗 / Wh'],['battery','剩余电量 / Wh'],['risk','累计风险积分 / m']].map(([kind,label])=><Curve key={kind} kind={kind} label={label} samples={detail?.samples} capacity={capacity} time={time} duration={duration}/>)}</div></Panel>;});

import {it,expect,vi} from 'vitest';
import React from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
vi.stubGlobal('window',{addEventListener:()=>{}});vi.stubGlobal('location',{hash:''});
const {useMission}=await import('./state');const {default:Map2D}=await import('./Map2D');
it('environment invalidation hides both selected and comparison future routes',()=>{
 const env={map_width:3,map_height:3,grid_resolution:10,base:[10,10],targets:[[20,20]],hard_occupancy:Array.from({length:3},()=>Array(3).fill(false)),safety_occupancy:Array.from({length:3},()=>Array(3).fill(false)),risk_field:Array.from({length:3},()=>Array(3).fill(0)),wind_field:Array.from({length:3},()=>Array.from({length:3},()=>[0,0]))};
 const a={solution_id:'a',trajectory:[{x_m:10,y_m:10,t_s:0},{x_m:20,y_m:20,t_s:2}]},b={...a,solution_id:'b'};const original=useMission.getState();
 try {useMission.setState({archive:{pareto_solutions:[a,b]},compareSid:'b',routeInvalidated:false});const visible=renderToStaticMarkup(React.createElement(Map2D,{env,solution:a}));expect(visible).toContain('data-testid="map-route"');expect(visible).toContain('#f6b859');useMission.setState({routeInvalidated:true});const invalid=renderToStaticMarkup(React.createElement(Map2D,{env,solution:a}));expect(invalid).not.toContain('data-testid="map-route"');expect(invalid).not.toContain('#f6b859');}
 finally {useMission.setState(original,true);}
});

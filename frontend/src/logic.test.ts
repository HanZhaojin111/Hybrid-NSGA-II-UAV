import {describe,it,expect,vi,beforeAll} from 'vitest';
vi.stubGlobal('window',{addEventListener:()=>{}});vi.stubGlobal('location',{hash:''});
const {atTime,sampleAt}=await import('./state');
const {searchTeaching,nondominatedRanks}=await import('./Explorer');
describe('physical playback and teaching logic',()=>{
 it('interpolates actual waypoint times and holds the route endpoint',()=>{const s={trajectory:[{x_m:0,y_m:0,t_s:0},{x_m:80,y_m:0,t_s:10},{x_m:80,y_m:40,t_s:15}]};expect(atTime(s,5).x_m).toBe(40);expect(atTime(s,12.5).y_m).toBe(20);expect(atTime(s,500).y_m).toBe(40);});
 it('preserves nonuniform risk integrals and instantaneous turn costs',()=>{const samples=[{t_s:0,distance:0,energy:0,risk:0,wind:[1,0]},{t_s:5,distance:40,energy:1,risk:2,wind:[1,0]},{t_s:5,distance:40,energy:1.2,risk:2,wind:[2,0]},{t_s:10,distance:80,energy:2,risk:8,wind:[2,0]}];expect(sampleAt(samples,2.5).risk).toBe(1);expect(sampleAt(samples,5).energy).toBe(1.2);expect(sampleAt(samples,7.5).risk).toBe(5);expect(sampleAt(samples,10).energy).toBe(2);});
 it('ranks dominance correctly including duplicate nondominated points',()=>{expect(nondominatedRanks([[1,3],[3,1],[2,4],[4,4],[1,3]])).toEqual([1,1,2,3,1]);});
 it('A* and Dijkstra agree on shortest cost and report actual records',()=>{const wall=new Set(['5,3','5,4','5,5','5,6']);const a=searchTeaching(wall,true),d=searchTeaching(wall,false);expect(a.length).toBe(d.length);expect(a.records.length).toBe(a.expanded);expect(a.expanded).toBeLessThanOrEqual(d.expanded);});
 it('search correctly identifies a disconnected goal',()=>{const walls=new Set(Array.from({length:14},(_,i)=>`7,${i}`));expect(searchTeaching(walls,true).length).toBeNull();});
});

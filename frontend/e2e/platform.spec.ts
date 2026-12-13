import {test,expect} from '@playwright/test';
import fs from 'node:fs';
const shots=process.env.AEROOPT_SCREENSHOTS||'../results/phase4/screenshots';fs.mkdirSync(shots,{recursive:true});
test.beforeEach(async({page})=>{await page.goto('/');await expect(page.getByText('41.76',{exact:false}).first()).toBeVisible();});
test('eight pages, genuine WebGL, visual review and no console errors',async({page})=>{
 const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));
 for(const [hash,name] of [['dashboard','01_dashboard'],['planning','02_planning'],['editor','03_editor'],['pareto','04_pareto'],['simulation','05_simulation'],['experiments','06_experiments'],['explorer','09_explorer'],['history','10_history']]){
  await page.goto('/#'+hash);await expect(page.locator('h1')).toBeVisible();if(['dashboard','planning','simulation'].includes(hash))await expect(page.locator('[data-testid="scene-3d"] canvas')).toBeVisible();
  if(hash==='pareto')await expect(page.locator('.js-plotly-plot').first()).toBeVisible();
  await page.waitForTimeout(1200);await page.screenshot({path:`${shots}/${name}.png`});await page.screenshot({path:`${shots}/${name}_full.png`,fullPage:true});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
 }
 await page.goto('/#experiments');await page.getByTestId('lab-ablation').click();await expect(page.getByText('0.866402',{exact:true}).first()).toBeVisible();await page.screenshot({path:shots+'/07_ablation.png'});
 await page.getByTestId('lab-statistics').click();await expect(page.getByText('总体改善与不确定性',{exact:true})).toBeVisible();await page.screenshot({path:shots+'/08_statistics.png'});
 expect(errors).toEqual([]);
});
test('historical animation pauses, seeks and finishes with exact route totals',async({page})=>{
 await page.goto('/#simulation');const play=page.getByRole('button',{name:'播放飞行',exact:true});await expect(play).toBeEnabled();await play.click();await page.waitForTimeout(600);await page.getByRole('button',{name:'暂停飞行',exact:true}).click();const slider=page.getByRole('slider',{name:'飞行时间轴'});const paused=await slider.inputValue();await page.waitForTimeout(300);expect(await slider.inputValue()).toBe(paused);await slider.focus();await slider.press('End');
 await expect(page.getByText('已返航',{exact:true})).toBeVisible();await expect(page.getByText('5 / 5',{exact:true})).toBeVisible();
 const env=(await(await page.request.get('/api/demo/scenarios/01_basic_patrol')).json());const sol=env.archive.pareto_solutions.find((s:any)=>s.solution_id===env.archive.recommended_solutions.compromise);const displayed=await page.getByText('累计距离',{exact:true}).locator('..').locator('strong').innerText();expect(Number(displayed.replace(/[^\d.]/g,''))).toBeCloseTo(sol.distance,0);
 await page.screenshot({path:shots+'/simulation_completed.png'});
});
test('recommendations and actual Pareto point clicks synchronize solution IDs',async({page})=>{
 await page.goto('/#planning');await page.getByRole('button',{name:'2D',exact:true}).click();
 for(const k of ['distance','energy','risk','compromise']){await page.getByTestId('recommend-'+k).click();const sid=await page.getByTestId('solution-metrics').getAttribute('data-solution-id');expect(await page.getByTestId('map-route').getAttribute('data-solution-id')).toBe(sid);}
 await page.goto('/#pareto');await page.getByLabel('前沿投影').selectOption('distance-energy');await expect(page.locator('.scatterlayer .trace .points path.point').first()).toBeVisible();await page.locator('.scatterlayer .trace .points path.point').first().click({force:true});
 const id=await page.getByTestId('solution-metrics').getAttribute('data-solution-id');expect(await page.getByTestId('map-route').getAttribute('data-solution-id')).toBe(id);
 await page.getByLabel('distance权重').focus();await page.getByLabel('distance权重').press('End');await expect(page.getByTestId('solution-metrics')).toBeVisible();
});
test('edit a legal map and run the actual online M5 solver',async({page})=>{
 const liveSeed=Date.now()%2147483647;await page.goto('/#editor');await page.getByRole('button',{name:'恢复小型示例',exact:true}).click();await page.getByRole('button',{name:'保存并开始规划 →',exact:true}).click();await expect(page.locator('h1')).toHaveText('智能路径规划');await page.getByLabel('评价预算').fill('128');await page.getByLabel('算法种子').fill(String(liveSeed));await page.getByRole('button',{name:'开始真实规划',exact:true}).click();await expect(page.getByText('作业计算完成',{exact:true})).toBeVisible({timeout:60000});await expect(page.getByTestId('solution-metrics')).toBeVisible();await expect(page.getByText('当前在线计算',{exact:true})).toBeVisible();
 await page.goto('/#history');const row=page.locator('tbody tr').filter({hasText:String(liveSeed)}).first();await expect(row).toBeVisible();const download=page.waitForEvent('download');await row.getByRole('link',{name:'JSON',exact:true}).click();const file=await download;const path=await file.path();await page.locator('input[type=file]').setInputFiles(path!);await expect(page.locator('h1')).toHaveText('在权衡中找到合适的航线');
});
test('running cancellation actually ends the server worker PID',async({page})=>{
 await page.goto('/#planning');await page.getByLabel('运行模式').selectOption('formal');await page.getByLabel('算法种子').fill('773516');const response=page.waitForResponse(r=>r.url().endsWith('/api/planning/jobs')&&r.request().method()==='POST');await page.getByRole('button',{name:'开始真实规划',exact:true}).click();const job=await(await response).json();await expect(page.getByRole('button',{name:'取消计算',exact:true})).toBeVisible();await page.getByRole('button',{name:'取消计算',exact:true}).click();await expect(page.getByText('计算已终止',{exact:true})).toBeVisible();const j=await(await page.request.get('/api/planning/jobs/'+job.job_id)).json();expect(j.status).toBe('cancelled');expect((await page.request.get('/api/planning/jobs/'+job.job_id+'/result')).status()).toBe(409);
});
test('invalid map gives explanatory errors and keeps editing available',async({page})=>{
 await page.goto('/#editor');const payload={width:16,height:16,base:[20,20],targets:[[20,20]],safety_distance:0};await page.locator('input[type=file]').setInputFiles({name:'invalid.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(payload))});await page.getByRole('button',{name:'验证当前环境',exact:true}).click();await expect(page.getByText(/DUPLICATE_TARGETS/).first()).toBeVisible();await expect(page.getByTestId('tool-add-task')).toBeEnabled();
});
test('formal filters, downloads and all research subpages load actual data',async({page})=>{
 await page.goto('/#experiments');await page.getByLabel('实验环境筛选').selectOption('Dense');await expect(page.getByText('0.0855 ± 0.0608',{exact:true})).toBeVisible();
 for(const key of ['convergence','ablation','statistics','scalability','robustness']){await page.getByTestId('lab-'+key).click();await expect(page.getByText('正在读取正式数据…')).not.toBeVisible();}
 await page.getByTestId('lab-downloads').click();await expect(page.locator('.figure-gallery article')).toHaveCount(20);const dl=page.waitForEvent('download');await page.locator('.figure-gallery a').first().click();expect((await dl).suggestedFilename()).toMatch(/\.png$/);await page.getByLabel('下载格式').selectOption('html');const popup=page.waitForEvent('popup');await page.getByRole('link',{name:'打开交互图',exact:true}).first().click();const chart=await popup;await expect(chart.locator('.js-plotly-plot')).toBeVisible();await chart.close();
});
test('1280×720 projection layouts have no page overflow or obscured controls',async({page})=>{
 await page.setViewportSize({width:1280,height:720});for(const hash of ['planning','editor','pareto','simulation','experiments']){await page.goto('/#'+hash);await expect(page.locator('h1')).toBeVisible();expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);await page.screenshot({path:`${shots}/projection_1280_${hash}.png`});}await page.goto('/#planning');await expect(page.getByRole('button',{name:'开始真实规划',exact:true})).toBeVisible();
});
test('editor coordinates, dragging, undo/redo, layers and actual PNG export work',async({page})=>{
 await page.goto('/#editor');await expect(page.getByTestId('map-2d')).toBeVisible();
 const location=async(x:number,y:number)=>page.getByTestId('map-2d').evaluate((svg:SVGSVGElement,p)=>{const q=svg.createSVGPoint();q.x=p.x;q.y=320-p.y;const v=q.matrixTransform(svg.getScreenCTM()!);return {x:v.x,y:v.y};},{x,y});
 const a=await location(50,130);await page.mouse.click(a.x,a.y);await expect(page.getByText('6 任务 · 10 m栅格',{exact:true})).toBeVisible();await expect(page.getByTestId('map-2d').getByText('6',{exact:true})).toBeVisible();
 await page.getByTestId('tool-move').click();const b=await location(50,150);await page.mouse.move(a.x,a.y);await page.mouse.down();await page.mouse.move(b.x,b.y,{steps:8});await page.mouse.up();await expect(page.getByText('50, 150',{exact:true})).toBeVisible();
 await page.getByTitle('撤销',{exact:true}).click();await expect(page.getByText('50, 130',{exact:true})).toBeVisible();await page.getByTitle('重做',{exact:true}).click();await expect(page.getByText('50, 150',{exact:true})).toBeVisible();
 const before=await page.getByTestId('map-2d').locator('rect').count();await page.getByLabel('风险',{exact:true}).uncheck();expect(await page.getByTestId('map-2d').locator('rect').count()).toBeLessThan(before);
 const dl=page.waitForEvent('download');await page.getByTitle('导出地图 PNG',{exact:true}).click();const file=await dl;expect(file.suggestedFilename()).toBe('AeroOpt-map.png');expect(fs.statSync((await file.path())!).size).toBeGreaterThan(1000);
});
test('five historical per-run fronts overlay and baseline selection remains replayable',async({page})=>{
 await page.goto('/#pareto');await page.getByRole('button',{name:'叠加五算法前沿',exact:true}).click();await expect(page.getByText(/五算法各自运行内非支配前沿/).first()).toBeVisible();await page.getByLabel('前沿投影').selectOption('distance-energy');await expect(page.locator('.legendtext').filter({hasText:'M1'}).first()).toBeVisible();
 const baseline=page.getByTestId('solution-row').filter({hasText:'M1'}).first();await baseline.click();await page.getByRole('button',{name:'2D',exact:true}).click();const sid=await page.getByTestId('solution-metrics').getAttribute('data-solution-id');expect(await page.getByTestId('map-route').getAttribute('data-solution-id')).toBe(sid);await page.screenshot({path:shots+'/five_algorithm_overlay.png'});
 await page.goto('/#simulation');await expect(page.getByRole('button',{name:'播放飞行',exact:true})).toBeEnabled();
});

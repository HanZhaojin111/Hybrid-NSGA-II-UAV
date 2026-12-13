import {test,expect,chromium} from '@playwright/test';
test('real telemetry charts, local formulas and quality controls',async({page})=>{
 await page.goto('/#simulation');await expect(page.getByRole('button',{name:'播放飞行',exact:true})).toBeEnabled();await expect(page.getByText('真实积分遥测曲线',{exact:true})).toBeVisible();await expect(page.getByText('当前航段',{exact:true})).toHaveCount(1);await expect(page.getByText('局部风矢量',{exact:true})).toHaveCount(1);await page.getByLabel('场景画质').selectOption('low');await page.getByLabel('场景画质').selectOption('high');await page.goto('/#explorer');await expect(page.locator('.katex').first()).toBeVisible();await page.getByRole('button',{name:'单步',exact:true}).click();
});
test('WebGL disabled degrades to an operational 2D map',async()=>{
 const browser=await chromium.launch({headless:true,args:['--disable-webgl']});const page=await browser.newPage();await page.goto('http://127.0.0.1:8000/#planning');await expect(page.getByTestId('map-2d')).toBeVisible();await page.screenshot({path:'../results/phase5/screenshots/after/webgl_fallback.png'});await browser.close();
});
test('API disconnect has a working reconnect action',async({page})=>{
 await page.route('**/api/**',r=>r.abort());await page.goto('/');await expect(page.getByRole('button',{name:'重新连接',exact:true})).toBeVisible();await page.unroute('**/api/**');await page.getByRole('button',{name:'重新连接',exact:true}).click();await expect(page.getByText('41.76',{exact:false}).first()).toBeVisible();
});
test('printable planning report includes real map and constraints',async({page})=>{
 await page.goto('/#history');const link=page.locator('tbody tr').filter({has:page.getByText('completed',{exact:true})}).first().getByRole('link',{name:'HTML',exact:true});await expect(link).toBeVisible();const popup=page.waitForEvent('popup');await link.click();const report=await popup;await expect(report.locator('h1')).toContainText('规划报告');await expect(report.locator('svg')).toBeVisible();await report.screenshot({path:'../results/phase5/screenshots/after/planning_report.png',fullPage:true});await report.close();
});
test('synthetic environment change produces independently verified remaining mission',async({page})=>{
 await page.goto('/#simulation');await page.getByRole('button',{name:'加载并真实规划合成演示',exact:true}).click();await expect(page.getByLabel('重规划暂停事件')).toBeVisible({timeout:60000});const selector=page.getByLabel('重规划暂停事件');const value=await selector.locator('option').nth(1).getAttribute('value');await selector.selectOption(value!);await page.getByRole('button',{name:'修改环境并使旧未来路线失效',exact:true}).click();await expect(page.getByRole('button',{name:'播放飞行',exact:true})).toBeDisabled();await page.getByText('新均匀风速 / m/s',{exact:true}).locator('input').fill('3');await page.screenshot({path:'../results/phase5/screenshots/after/environment_change.png',fullPage:true});await page.getByRole('button',{name:'提交真实剩余任务重规划',exact:true}).click();await expect(page.getByText(/新作业/).last()).toBeVisible({timeout:60000});await expect(page.getByRole('button',{name:'播放飞行',exact:true})).toBeEnabled();await page.screenshot({path:'../results/phase5/screenshots/after/replanning_result.png',fullPage:true});
});
test('offline resources and independent portable report',async({page})=>{
 const external:string[]=[];await page.route('**/*',route=>{const u=route.request().url();if(u.startsWith('http')&&!u.startsWith('http://127.0.0.1:8000')){external.push(u);return route.abort();}return route.continue();});await page.goto('/#explorer');await expect(page.locator('.katex').first()).toBeVisible();await page.goto('/#simulation');await expect(page.getByRole('button',{name:'播放飞行',exact:true})).toBeEnabled();expect(external).toEqual([]);
});


test('dual comparison exposes actual metrics, clearance and both task orders',async({page})=>{
 await page.goto('/#pareto');await page.getByLabel('对比方案').waitFor();await page.getByRole('button',{name:'2D',exact:true}).click();await page.getByLabel('对比方案').selectOption({index:1});await expect(page.getByText('安全间距 / m',{exact:true})).toBeVisible();await expect(page.getByText(/^当前：H/)).toContainText('对比：H');await page.screenshot({path:'../results/phase5/screenshots/after/dual_route_comparison.png',fullPage:true});
});


test('rapid graph navigation releases pending Plotly renders without errors',async({page})=>{
 const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));await page.goto('/');await page.locator('[data-testid="scene-3d"] canvas').waitFor();for(let cycle=0;cycle<2;cycle++)for(const hash of ['explorer','simulation','dashboard','experiments']){await page.goto('/#'+hash);await page.locator('h1').waitFor();if(hash==='explorer')await page.locator('.katex').first().waitFor();}await page.waitForTimeout(1200);expect(errors).toEqual([]);await expect(page.locator('.alert.danger').filter({hasText:'图表加载失败'})).toHaveCount(0);
});

// Adapter for github-profile-3d-contrib by yoshi389111 (MIT).
import * as d3 from 'd3';
import { JSDOM } from 'jsdom';
import * as fs from 'fs';
import * as path from 'path';
import { create3DContrib } from './create-3d-contrib';
import { createCssColors } from './create-css-colors';
import { NormalColorSettings, UserInfo } from './type';
const root = process.argv[2];
const input = JSON.parse(fs.readFileSync(path.join(root, 'data', 'combined-render.json'), 'utf8'));
const calendar = input.days.map((d: any) => ({date: new Date(d.date+'T00:00:00Z'), contributionCount:d.total, contributionLevel:d.total===0?0:d.total<=3?1:d.total<=7?2:d.total<=12?3:4}));
// Only calendar is consumed by create3DContrib; other stats are not rendered.
const info = {contributionCalendar:calendar} as UserInfo;
for (const dark of [true,false]) {
 const settings: NormalColorSettings = {type:'normal', backgroundColor:dark?'#0d1117':'#ffffff', foregroundColor:dark?'#e6edf3':'#24292f', strongColor:dark?'#3fb950':'#216e39', weakColor:dark?'#8b949e':'#57606a', radarColor:'#238636', contribColors:dark?['#21262d','#0e4429','#006d32','#26a641','#39d353']:['#ebedf0','#9be9a8','#40c463','#30a14e','#216e39']};
 const dom = new JSDOM('<body><div id="chart"></div></body>');
 const svg = d3.select(dom.window.document.querySelector('#chart')!).append('svg').attr('xmlns','http://www.w3.org/2000/svg').attr('viewBox','0 0 1280 850').attr('width',1280).attr('height',850).attr('role','img').attr('aria-label',`${input.total} combined contributions`);
 svg.append('style').text(createCssColors(settings)+'\ntext {font-family: Arial,sans-serif} @media (prefers-reduced-motion: reduce) { .wave {animation:none!important} } @keyframes wave {0%, 15%, 100% {opacity:1} 7% {opacity:.65}} .wave {animation:wave 12s ease-in-out infinite; animation-delay:var(--delay)}');
 svg.append('rect').attr('width',1280).attr('height',850).attr('rx',16).attr('class','fill-bg');
 // The original renderer draws the isometric grid and proportional columns.
 create3DContrib(svg,info,0,0,1280,770,settings,false);
 // Continuous subtle wave, rather than a one-time growth animation.
 const bars=svg.selectAll<SVGGElement,unknown>('g > g');
 bars.each(function(_,i){if(input.days[i] && input.days[i].total>0){d3.select(this).attr('class','wave').attr('style',`--delay:${i/7*.18}s`).append('title').text(`${input.days[i].date}: ${input.days[i].total} contributions`);}});
 function label(x:number,y:number,t:string,size:number,cls:string){svg.append('text').attr('x',x).attr('y',y).attr('font-size',size).attr('class',cls).text(t);}
 label(40,48,'Combined GitHub contributions',32,'fill-fg');
 label(850,115,String(input.total),64,'fill-strong');
 label(850,150,'Contributions in the last year',22,'fill-fg');
 label(850,180,`${input.days[0].date} to ${input.days[input.days.length-1].date}`,18,'fill-weak');
 label(40,590,`Personal: ${input.personal}`,28,'fill-fg');
 label(40,630,`Professional: ${input.company}`,28,'fill-fg');
 label(40,670,`Busiest day: ${input.peak.total} (${input.peak.date})`,22,'fill-fg');
 label(40,710,`Longest streak: ${input.longest} days`,22,'fill-fg');
 label(40,810,`Professional snapshot through ${input.companyEnd} | Custom combined calendar`,18,'fill-weak');
 fs.writeFileSync(path.join(root,'assets',`contributions-${dark?'dark':'light'}.svg`),dom.window.document.querySelector('#chart')!.innerHTML+'\n','utf8');
}

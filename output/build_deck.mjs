import fs from 'node:fs/promises';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
const require = createRequire(import.meta.url);
const { Presentation, PresentationFile } = require('@oai/artifact-tool');

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const OUT = path.join(ROOT, 'output');
const PRIVATE = path.join(OUT, 'deck-build');
await fs.mkdir(PRIVATE, {recursive:true});
const d = JSON.parse(await fs.readFile(path.join(OUT,'evaluation.json'),'utf8'));
const m=d.metrics;
const P=Presentation.create({slideSize:{width:1280,height:720}});
const C={paper:'#F3F0E5',ink:'#24231F',muted:'#6E6B63',teal:'#286B5A',orange:'#C9764D',panel:'#FFFDF6',line:'#D8D2C3',pale:'#E7E1D1',red:'#A94D37'};
const FONT='Georgia';
function shape(slide,name,geometry,x,y,w,h,fill='none',lineFill='none',lineWidth=0){
  return slide.shapes.add({name,geometry,position:{left:x,top:y,width:w,height:h},fill,line:{style:'solid',fill:lineFill,width:lineWidth}});
}
function text(slide,name,str,x,y,w,h,pt=18,color=C.ink,bold=false,opts={}){
  const s=shape(slide,name,'textbox',x,y,w,h,'none');
  s.text=str;
  s.text.style={typeface:opts.font||FONT,fontSize:`${pt}pt`,color,bold,verticalAlignment:opts.vAlign||'top',alignment:opts.align||'left',autoFit:'shrinkText',wrap:'square',insets:0};
  return s;
}
function rect(slide,name,x,y,w,h,fill,r=0){const s=shape(slide,name,r?'roundRect':'rect',x,y,w,h,fill);if(r)s.borderRadius=r;return s;}
function line(slide,name,x,y,w,h,color){return rect(slide,name,x,y,w,h,color);}
function footer(slide,num,label='TESTIMONY CONTRADICTION DETECTOR'){
  line(slide,'footer-rule',64,674,1152,1,C.line);
  text(slide,'footer-label',label,64,685,820,17,9,C.muted,true,{font:'Georgia'});
  text(slide,'page-number',String(num).padStart(2,'0'),1163,683,52,20,10,C.muted,true,{font:'Georgia',align:'right'});
}
function base(title,sub,num,kicker='FINAL PROJECT'){
  const s=P.slides.add({width:1280,height:720,background:{fill:C.paper}});
  text(s,'section-kicker',kicker,64,32,600,20,10,C.teal,true,{font:'Georgia'});
  text(s,'slide-title',title,64,63,1145,58,31,C.ink,true);
  if(sub)text(s,'slide-subtitle',sub.replace(/[.]$/,''),66,125,1120,44,15,C.muted,false);
  line(s,'title-accent',66,178,92,3,C.orange);
  footer(s,num); return s;
}
function notes(s,lines){s.speakerNotes.text=lines;}

// 1 — Cover: editable, case-specific visual of conflicting accounts.
{
 const s=P.slides.add({width:1280,height:720,background:{fill:C.paper}});
 text(s,'cover-kicker','KNOWLEDGE-BASED SYSTEM ENGINEERING',72,66,650,24,12,C.teal,true,{font:'Georgia'});
 text(s,'cover-title','Testimony\nContradiction\nDetector',72,137,640,242,40,C.ink,true);
 text(s,'cover-subtitle','A system to detect, explain, and prioritize conflicts in witness statements',76,412,565,78,19,C.muted);
 line(s,'cover-accent',76,523,96,5,C.orange);
 text(s,'cover-meta','FINAL PROJECT / WEEKS 11–16',76,550,470,24,11,C.muted,true,{font:'Georgia'});
 rect(s,'case-illustration-panel',760,76,445,548,C.pale,24);
 rect(s,'claim-one',806,180,350,112,C.panel,14);rect(s,'claim-one-accent',806,180,7,112,C.orange);
 text(s,'claim-one-text','“Budi was at the cafe”',830,199,305,36,17,C.ink);
 text(s,'claim-one-meta','ANI  /  20:00',830,244,280,20,10,C.muted,true,{font:'Georgia'});
 rect(s,'claim-two',806,390,350,112,C.panel,14);rect(s,'claim-two-accent',806,390,7,112,C.teal);
 text(s,'claim-two-text','“Budi was at the office”',830,409,305,36,17,C.ink);
 text(s,'claim-two-meta','CICI  /  20:10',830,454,280,20,10,C.muted,true,{font:'Georgia'});
 line(s,'case-connector',975,292,3,45,C.orange);
 rect(s,'conflict-node',939,337,76,44,C.ink,20);text(s,'not-equal','≠',939,338,76,40,20,C.paper,true,{font:'Georgia',align:'center',vAlign:'middle'});
 text(s,'case-rule','25 min travel time required',806,538,350,25,13,C.teal,true,{font:'Georgia'});
 notes(s,['Introduce the project as a knowledge-based prototype for structured witness statements.','The system flags contradictions for human review; it does not decide who is lying.']);
}

// 2 — Problem
{
 const s=base('Manual comparison grows quickly','Small cases already create many statement pairs to review.',2,'THE PROBLEM');
 text(s,'pair-equation','n × (n − 1) ÷ 2',92,238,420,80,32,C.teal,true);
 text(s,'pair-equation-label','unique pairs of witnesses',96,322,390,32,16,C.muted);
 text(s,'five-witness-number','5',640,226,170,112,60,C.orange,true,{align:'center'});
 text(s,'five-witness-label','witnesses',640,334,170,28,15,C.ink,true,{align:'center'});
 text(s,'ten-pair-number','10',860,226,190,112,60,C.ink,true,{align:'center'});
 text(s,'ten-pair-label','statement pairs',860,334,190,28,15,C.ink,true,{align:'center'});
 line(s,'arrow',814,278,34,3,C.orange);
 text(s,'problem-detail','Time, place, and travel constraints can hide conflicts that are easy to miss by hand.',96,438,930,67,20,C.ink);
 text(s,'need-detail','Reviewers need the conflicting claims and the reason they cannot both hold.',96,533,950,48,17,C.teal,true);
 notes(s,['With five witnesses there are ten unique pairs, before considering multiple claims per witness.','The project focuses on explaining exactly which structured claims and rules conflict.']);
}

// 3 — Scope
{
 const s=base('Two contradiction rules are in scope','The prototype checks explicit location and travel-time constraints.',3,'DETECTION SCOPE');
 text(s,'rule-one-number','01',86,232,82,46,20,C.orange,true,{font:'Georgia'});
 text(s,'rule-one-title','One location at a time',180,220,440,38,22,C.ink,true);
 text(s,'rule-one-copy','The same person cannot be reported in two different places at the same moment.',180,267,460,70,16,C.muted);
 line(s,'column-divider',664,218,1,206,C.line);
 text(s,'rule-two-number','02',708,232,82,46,20,C.teal,true,{font:'Georgia'});
 text(s,'rule-two-title','Minimum travel time',802,220,390,38,22,C.ink,true);
 text(s,'rule-two-copy','Different locations must be separated by at least the configured travel duration.',802,267,380,70,16,C.muted);
 line(s,'scope-divider',96,440,1080,1,C.line);
 text(s,'out-scope-label','NOT IN THIS PROTOTYPE',96,471,300,22,11,C.red,true,{font:'Georgia'});
 text(s,'out-scope-copy','Free-text extraction / changing interview accounts / visibility and lighting reasoning',96,508,990,38,15,C.muted);
 notes(s,['State the boundary clearly: the implemented evaluator covers two rule families.','Other contradiction types were discussed in the proposal, but remain future work.']);
}

// 4 — Architecture
{
 const s=base('Four components turn claims into explanations','Each technology has a separate role in the reasoning pipeline.',4,'SYSTEM DESIGN');
 const xs=[75,365,655,945], names=['OWL ontology','Prolog rules','Z3 solver','Neo4j graph'], desc=['Describe cases, people,\nplaces, claims','Infer place hierarchy;\nencode domain predicates','Check claim pairs; return\ntracked unsat cores','Store links; count conflicts\nfor review priority'], accents=[C.orange,C.teal,C.ink,C.orange];
 for(let i=0;i<4;i++){
   text(s,`component-num-${i}`,`0${i+1}`,xs[i],223,48,24,12,accents[i],true,{font:'Georgia'});
   line(s,`component-rule-${i}`,xs[i],255,220,3,accents[i]);
   text(s,`component-title-${i}`,names[i],xs[i],279,230,34,19,C.ink,true);
   text(s,`component-copy-${i}`,desc[i],xs[i],327,230,72,14,C.muted);
   if(i<3){text(s,`arrow-${i}`,'→',xs[i]+236,286,42,34,23,C.orange,true,{font:'Georgia',align:'center'});}
 }
 text(s,'data-flow','structured input  →  derived facts  →  consistency check  →  conflict report + case graph',78,469,1125,40,16,C.teal,true,{font:'Georgia'});
 text(s,'explanation-promise','The report names the statements and rule that make a claim pair inconsistent.',78,540,1040,40,17,C.ink);
 notes(s,['Explain what each technology contributes rather than presenting a tool list.','Z3 provides the consistency check and core. Neo4j degree is a separate review-priority view.']);
}

// 5 — Walkthrough
{
 const s=base('Example: ten minutes cannot cover a 25-minute trip','Ani and Cici make claims about Budi on the same evening.',5,'CASE WALKTHROUGH');
 line(s,'timeline',139,318,942,4,C.line);
 rect(s,'time-dot-a',262,300,36,36,C.orange,18);rect(s,'time-dot-c',908,300,36,36,C.teal,18);
 text(s,'time-a','20:00',222,240,116,34,20,C.ink,true,{align:'center'});
 text(s,'place-a','Cafe / Ani',201,348,160,31,15,C.muted,false,{align:'center'});
 text(s,'time-c','20:10',868,240,116,34,20,C.ink,true,{align:'center'});
 text(s,'place-c','Office / Cici',845,348,160,31,15,C.muted,false,{align:'center'});
 text(s,'elapsed','10 min elapsed',485,279,250,28,13,C.red,true,{font:'Georgia',align:'center'});
 rect(s,'required-bar',440,411,330,8,C.teal);
 text(s,'required-time','25 min minimum travel',470,434,275,28,14,C.teal,true,{font:'Georgia',align:'center'});
 text(s,'unsat-title','Z3 result: UNSAT',113,522,260,32,20,C.ink,true);
 text(s,'unsat-core','Core: Ani claim  +  Cici claim  +  R2 travel-time rule',389,523,790,31,16,C.muted);
 notes(s,['Walk through the numbers: observations are ten minutes apart while the configured minimum travel time is twenty-five minutes.','The core contains the two statement assumptions and the travel-time rule. It explains incompatibility, not intent.']);
}

// 6 — Demo UI
{
 const s=base('The demo makes each conflict inspectable','A presenter can select a fictional case and read the claims, rule, core, and review order.',6,'DEMO INTERFACE');
 rect(s,'ui-frame',94,215,1090,388,C.panel,12);
 rect(s,'ui-topline',94,215,1090,44,C.ink,12);
 text(s,'ui-title','Testimony Contradiction Detector',118,226,650,20,12,C.paper,true,{font:'Georgia'});
 text(s,'ui-select-label','FICTIONAL CASE   Missing Laptop — Three Witnesses',125,281,760,23,12,C.muted,true,{font:'Georgia'});
 line(s,'ui-sep',125,317,1018,1,C.line);
 text(s,'ui-left-label','STATEMENTS',125,334,340,20,10,C.teal,true,{font:'Georgia'});
 text(s,'ui-claims','A1 / Ani    Cafe, 20:00\nC1 / Cici   Office, 20:05\nD1 / Dodi   Office, 20:08',125,370,395,106,15,C.ink);
 line(s,'ui-mid-rule',562,334,1,214,C.line);
 text(s,'ui-right-label','CONFLICTS FOUND  2',594,334,390,20,10,C.red,true,{font:'Georgia'});
 text(s,'ui-core-one','A1 + C1 + R2   /   5 min vs 25 min',594,371,510,28,13,C.ink);
 text(s,'ui-core-two','A1 + D1 + R2   /   8 min vs 25 min',594,418,510,28,13,C.ink);
 text(s,'ui-rank','Review priority   A1 / 2 conflicts     C1 / 1     D1 / 1',594,488,510,46,13,C.teal,true,{font:'Georgia'});
 text(s,'ui-limitation','Priority highlights frequency of conflict; it is not a credibility score.',125,565,990,24,11,C.muted,false,{font:'Georgia'});
 notes(s,['The UI is a small local browser demo over the same Z3 analyzer.','Select a case to show its structured claims, conflict explanations, unsat cores, and degree ranking.']);
}

// 7 — Evaluation method
{
 const s=base('Evaluation compares outputs with planted conflicts','Three fictional scenarios provide six expected claim pairs.',7,'EVALUATION');
 const vals=[['Detection','Precision, recall, F1','Compare found pairs with labelled pairs'],['Explanation','Core coverage','Check both claim labels and a rule label'],['Review priority','Top-1 check','Check highest conflict degree in the labelled three-witness case']];
 for(let i=0;i<3;i++){
   const y=224+i*112;
   text(s,`eval-stage-${i}`,`0${i+1}`,92,y,62,32,16,i===1?C.teal:C.orange,true,{font:'Georgia'});
   text(s,`eval-name-${i}`,vals[i][0],171,y,290,34,20,C.ink,true);
   text(s,`eval-metric-${i}`,vals[i][1],485,y,260,30,15,C.teal,true,{font:'Georgia'});
   text(s,`eval-how-${i}`,vals[i][2],760,y,420,52,14,C.muted);
   if(i<2)line(s,`eval-line-${i}`,171,y+72,1004,1,C.line);
 }
 text(s,'eval-caveat','Labels are synthetic and authored with the rules; this checks the prototype, not real-world accuracy.',92,582,1088,32,12,C.red,true,{font:'Georgia'});
 notes(s,['Explain how the ground truth is defined by the fictional scenarios.','The ranking check is limited to one case and measures review frequency only.']);
}

// 8 — Results
{
 const s=base('All six labelled conflicts were found','No false positives or false negatives appeared in the three-case evaluation.',8,'EVALUATION RESULTS');
 const metrics=[['PRECISION',m.precision.toFixed(2)],['RECALL',m.recall.toFixed(2)],['F1',m.f1.toFixed(2)],['CORE COVERAGE',m.unsat_core_statement_and_rule_coverage.toFixed(2)]];
 for(let i=0;i<4;i++){
  const x=88+i*285;
  text(s,`metric-label-${i}`,metrics[i][0],x,225,250,22,10,C.muted,true,{font:'Georgia',align:'center'});
  text(s,`metric-value-${i}`,metrics[i][1],x,257,250,75,38,i===1?C.teal:C.ink,true,{align:'center'});
 }
 line(s,'results-table-top',95,377,1080,2,C.ink);
 const rows=d.cases;
 text(s,'results-table-head','SCENARIO',106,395,460,22,10,C.muted,true,{font:'Georgia'});
 text(s,'results-table-head-exp','EXPECTED',681,395,150,22,10,C.muted,true,{font:'Georgia',align:'center'});
 text(s,'results-table-head-found','FOUND',942,395,150,22,10,C.muted,true,{font:'Georgia',align:'center'});
 rows.forEach((r,i)=>{const y=438+i*43;line(s,`results-row-line-${i}`,105,y-7,1060,1,C.line);text(s,`results-case-${i}`,r.case_id.replaceAll('_',' '),106,y,460,24,13,C.ink);text(s,`results-exp-${i}`,String(r.expected),681,y,150,24,14,C.ink,true,{align:'center'});text(s,`results-found-${i}`,String(r.detected),942,y,150,24,14,C.teal,true,{align:'center'});});
 text(s,'results-caveat','Small synthetic sample / not a benchmark of real testimony',98,595,800,22,11,C.red,true,{font:'Georgia'});
 notes(s,['Report exact measures and the sample scope together.','Perfect scores here reflect agreement with six planted pairs in three synthetic cases; they should not be generalized.']);
}

// 9 — Graph ranking
{
 const s=base('Conflict degree can prioritize a review queue','The three-witness case puts A1 in two conflicts; C1 and D1 appear once each.',9,'GRAPH VIEW');
 const rows=[['A1 / Ani',2,C.orange],['C1 / Cici',1,C.teal],['D1 / Dodi',1,C.teal]];
 rows.forEach((r,i)=>{
  const y=242+i*92;
  text(s,`rank-claim-${i}`,r[0],105,y,210,30,16,C.ink,true);
  rect(s,`rank-bar-${i}`,335,y+2,Math.max(145,r[1]*190),30,r[2],4);
  text(s,`rank-score-${i}`,`${r[1]} conflict${r[1]>1?'s':''}`,735,y+2,190,30,14,C.muted,true,{font:'Georgia'});
 });
 line(s,'rank-scale',335,510,4,14,C.ink);line(s,'rank-scale2',525,510,4,14,C.ink);line(s,'rank-scale3',715,510,4,14,C.ink);
 text(s,'rank-scale-0','0',327,531,22,18,10,C.muted,false,{font:'Georgia'});text(s,'rank-scale-1','1',517,531,22,18,10,C.muted,false,{font:'Georgia'});text(s,'rank-scale-2','2',707,531,22,18,10,C.muted,false,{font:'Georgia'});
 text(s,'rank-warning','This ranks review priority by conflict frequency. It does not tell us which witness is wrong or lying.',105,588,1040,38,13,C.red,true,{font:'Georgia'});
 notes(s,['A1 has degree two because it participates in both detected conflicts in this scenario.','Avoid calling this a lie score. Additional evidence and human review are required to assess credibility.']);
}

// 10 — Close / limitations
{
 const s=base('A transparent prototype, with a clear next step','The system shows where claims clash and which rules explain the conflict.',10,'CONCLUSION');
 text(s,'close-summary','Ontology  +  Prolog  +  Z3  +  Neo4j',100,235,1060,56,26,C.teal,true,{align:'center'});
 line(s,'close-rule',199,322,882,2,C.line);
 text(s,'close-what-works','Implemented and demonstrated',118,363,450,32,16,C.ink,true);
 text(s,'close-work-list','Structured case input\nTwo contradiction rules\nUnsat-core explanations\nCase graph and review degree',118,410,458,142,15,C.muted);
 text(s,'close-next','Next: expand independently reviewed cases, model time uncertainty, and evaluate broader rules.',664,363,500,36,16,C.ink,true);
 text(s,'close-next-sub','Do not infer truthfulness from contradiction frequency.',664,415,480,54,16,C.red,true);
 text(s,'thank-you','Thank you',102,574,1065,38,24,C.ink,true,{align:'center'});
 notes(s,['Summarize that the prototype identifies incompatible claims and explains the domain rule.','Invite feedback on the narrow scope and what evidence a future credibility model would require.']);
}

const pptx=await PresentationFile.exportPptx(P);
await pptx.save(path.join(PRIVATE,'candidate.pptx'));
for(let i=0;i<P.slides.items.length;i++){
  const png=await P.export({slide:P.slides.getItem(i),format:'png',scale:1});
  await fs.writeFile(path.join(PRIVATE,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));
}
console.log(`Wrote ${P.slides.items.length} slides`);


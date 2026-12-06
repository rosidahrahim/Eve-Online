const fs=require('fs');
const D=require('docx');
const {Document,Packer,Paragraph,TextRun,Table,TableRow,TableCell,WidthType,ShadingType,BorderStyle,HeadingLevel,LevelFormat,AlignmentType,ImageRun,Footer,Header,PageNumber,Tab,TabStopType,PageOrientation,ExternalHyperlink}=D;
const path=require('path');
const ROOT=path.resolve(__dirname,'..'), BUILD=process.env.PT_BUILD;
const slug=process.argv[2], outName=process.argv[3];
const data=JSON.parse(fs.readFileSync(`${BUILD}/json/${slug}.json`,'utf8'));
const REG=JSON.parse(fs.readFileSync(`${ROOT}/_tools/versions.json`,'utf8'));
const PAGE=REG.pages.find(p=>p.slug===slug);
const LONGD=d=>{const x=new Date(d+'T00:00:00Z');return x.getUTCDate()+' '+x.toLocaleString('en-GB',{month:'long',timeZone:'UTC'})+' '+x.getUTCFullYear()};
const LOGO=fs.readFileSync(`${ROOT}/assets/logo-128.png`);
const CLAUDE=fs.readFileSync(`${ROOT}/assets/claude-badge-96.png`);
const FONT='Arial';
const DROP=[/^1 Purpose.*References$/,/^Highlight best/,/^■ best/,/^(15 min|Leads to|Comes from|Biggest ship through|Sort by|Code search|Filters.*|\d+ of \d+ codes|Site tier|Ship|Time on site)$/,/^Cheapest route\s*Omega/,/^\d+ of \d+ checked$/,/^Candidate$/,/^Months of Omega$/,/^← ?Back/i,/^History table$/];
const txt=b=>(b.r||[]).map(r=>r.t).join('');
function gasFix(arr){const out=[];for(const b of arr){
  const t=b.k==='p'?txt(b):'';
  const m=t.match(/^(.+? Reservoir)\s*(.+?)\s*Gas\s*((?:C\d+\s*)+)Total gas\s*(.+?)\s*Site value\s*(.+?)\s*Haul, 15 min\s*(.+?)\s*Sleeper DPS\s*(.+)$/);
  if(m){out.push({k:'h',lvl:2,r:[{t:m[1],b:false,i:false,c:false}]});
    out.push({k:'p',r:[{t:'Location: ',b:true},{t:m[2].trim()+'.  '},{t:'Gas: ',b:true},{t:m[3].trim().split(/\s+/).join(', ')+'.  '},{t:'Total gas: ',b:true},{t:m[4]+'.  '},{t:'Site value: ',b:true},{t:m[5]+'.  '},{t:'Haul, 15 min: ',b:true},{t:m[6]+'.  '},{t:'Sleeper DPS: ',b:true},{t:m[7]+'.'}].map(x=>({b:false,i:false,c:false,...x}))});
  } else out.push(b)} return out}
let blocks=data.blocks.filter(b=>!(b.k==='p'&&DROP.some(re=>re.test(txt(b).trim()))));
if(slug==='gas'){ blocks=gasFix(blocks);
  const a=blocks.findIndex(x=>x.k==='h'&&txt(x)==='Gas explorer'), z=blocks.findIndex(x=>x.k==='h'&&txt(x)==='Ships');
  if(a>=0&&z>a) blocks.splice(a,z-a);
  blocks.forEach(x=>{if(x.k==='p'&&x.r.length===1&&/both gases here$/.test(x.r[0].t)&&!/\(both gases here\)$/.test(x.r[0].t)) x.r[0].t=x.r[0].t.replace(/\s*both gases here$/,' (both gases here)');});
}
if(slug==='plex-math'){const a=blocks.findIndex(x=>x.k==='h'&&txt(x)==='Your numbers'), z=blocks.findIndex(x=>x.k==='h'&&txt(x)==='Omega');
  if(a>=0&&z>a) blocks.splice(a,z-a,{k:'p',r:[{t:'The price inputs and the cheapest-route calculator are interactive and live on the web page. The tables below use the 19 Nov 2026 sheet snapshot.',b:false,i:true,c:false}]});}
const wide=blocks.some(b=>b.k==='t'&&Math.max(...b.rows.map(r=>r.c.length))>=6);
const PW=wide?16838:11906, PH=wide?11906:16838, M=1134;
const CW=PW-2*M;
const mkRuns=(rs,o={})=>(rs||[]).map(r=>new TextRun({text:r.t,bold:r.b||o.bold,italics:r.i,font:r.c?'Consolas':FONT,size:o.size,color:o.color}));
const children=[];
let ordInst=0, prevOrd=false;
const bd={style:BorderStyle.SINGLE,size:4,color:'C5CFD8'};
const borders={top:bd,bottom:bd,left:bd,right:bd};
function table(b){
  const keep=[];const nn=Math.max(...b.rows.map(r=>r.c.length));for(let i=0;i<nn;i++) if(b.rows.some(r=>r.c[i]&&txt({r:r.c[i]}).trim())) keep.push(i);
  b={...b,rows:b.rows.map(r=>({...r,c:keep.map(i=>r.c[i]||[])}))};
  const n=Math.max(...b.rows.map(r=>r.c.length));
  const lens=Array(n).fill(4);
  b.rows.forEach(r=>r.c.forEach((c,i)=>{lens[i]=Math.max(lens[i],Math.min(40,txt({r:c}).length))}));
  const w=lens.map(l=>Math.sqrt(l)+1); const sw=w.reduce((a,x)=>a+x,0);
  let cols=w.map(x=>Math.floor(CW*x/sw)); cols[n-1]+=CW-cols.reduce((a,x)=>a+x,0);
  const sz=n>=6?16:n>=4?18:20;
  const rows=b.rows.map((r,ri)=>{
    const hd=r.h||(ri===0&&b.rows.some(x=>x.h)&&false);
    const cells=[];
    for(let i=0;i<n;i++){
      const c=r.c[i]||[];
      cells.push(new TableCell({width:{size:cols[i],type:WidthType.DXA},borders,
        shading:hd?{type:ShadingType.CLEAR,fill:'0A6F8C',color:'auto'}:(ri%2===0?{type:ShadingType.CLEAR,fill:'F1F5F8',color:'auto'}:undefined),
        margins:{top:60,bottom:60,left:90,right:90},
        children:[new Paragraph({children:mkRuns(c,{size:sz,bold:hd,color:hd?'FFFFFF':undefined})})]}));
    }
    return new TableRow({tableHeader:hd,cantSplit:true,children:cells});
  });
  return new Table({width:{size:CW,type:WidthType.DXA},columnWidths:cols,rows});
}
let titleDone=false;
for(const b of blocks){
  if(b.k!=='li') prevOrd=false;
  if(b.k==='h'){
    if(!titleDone && b.lvl===1){children.push(new Paragraph({heading:HeadingLevel.TITLE,children:mkRuns(b.r)}));children.push(new Paragraph({spacing:{after:80},children:[new TextRun({text:`Version ${PAGE.version}  |  ${LONGD(PAGE.date)}  |  ${REG.brand}`,font:FONT,size:20,bold:true,color:'55677A'})]}));
children.push(new Paragraph({spacing:{after:200},children:[new ImageRun({type:'png',data:CLAUDE,transformation:{width:48,height:48},altText:{title:'Claude logo',description:'Claude logo',name:'claude-t'}}),new TextRun({text:'  Made with Claude',font:FONT,size:20,bold:true,color:'55677A'})]}));titleDone=true;continue;}
    const lv=[HeadingLevel.HEADING_1,HeadingLevel.HEADING_1,HeadingLevel.HEADING_2,HeadingLevel.HEADING_3][Math.min(Math.max(b.lvl-1,1),3)];
    children.push(new Paragraph({heading:lv,children:mkRuns(b.r)}));
  } else if(b.k==='p'){
    const isDisc=/^Made with Claude\./.test(txt(b));
    children.push(new Paragraph({spacing:{before:isDisc?240:0,after:b.cl?80:120},indent:b.cl?{left:700,hanging:700}:undefined,children:[...(isDisc?[new ImageRun({type:'png',data:CLAUDE,transformation:{width:34,height:34},altText:{title:'Claude logo',description:'Claude logo',name:'claude'}}),new TextRun({text:'  ',font:FONT})]:[]),...mkRuns(b.r)]}));
  } else if(b.k==='li'){
    if(b.ord&&!prevOrd) ordInst++;
    prevOrd=b.ord;
    children.push(new Paragraph({numbering:b.ord?{reference:'num',level:Math.min(b.lvl,2),instance:ordInst}:{reference:'bul',level:Math.min(b.lvl,2)},spacing:{after:60},children:mkRuns(b.r)}));
  } else if(b.k==='t'){
    children.push(table(b)); children.push(new Paragraph({spacing:{after:120},children:[]}));
  } else if(b.k==='img'){
    const buf=fs.readFileSync(b.path);
    let w=buf.readUInt32BE(16),h=buf.readUInt32BE(20);
    const maxW=Math.min(560,CW/15); const sc=Math.min(1,maxW/w);
    children.push(new Paragraph({alignment:AlignmentType.CENTER,spacing:{after:120},children:[new ImageRun({type:b.ext==='jpeg'?'jpg':b.ext,data:buf,transformation:{width:Math.round(w*sc),height:Math.round(h*sc)},altText:{title:'Screenshot',description:'Screenshot from the guide',name:'img'}})]}));
  }
}
children.push(new Paragraph({spacing:{before:240},border:{top:{style:BorderStyle.SINGLE,size:4,color:'C5CFD8',space:6}},children:[new TextRun({text:`This is version ${PAGE.version} dated ${LONGD(PAGE.date)}. The latest edition is always at ${REG.site_url}${slug}/`,font:FONT,size:16,color:'55677A'})]}));
const lvl=(f,i)=>({level:i,format:f,text:f===LevelFormat.BULLET?['•','–','·'][i]:`%${i+1}.`,alignment:AlignmentType.LEFT,style:{paragraph:{indent:{left:540+i*360,hanging:300}}}});
const doc=new Document({
  title:`${PAGE.title} v${PAGE.version}`,creator:REG.brand,description:`${PAGE.title}, version ${PAGE.version}, ${LONGD(PAGE.date)}`,
  styles:{default:{document:{run:{font:FONT,size:21}}},
    paragraphStyles:[
      {id:'Title',name:'Title',basedOn:'Normal',run:{font:FONT,size:44,bold:true,color:'A84F00'},paragraph:{spacing:{before:0,after:160},keepNext:true}},
      {id:'Heading1',name:'Heading 1',basedOn:'Normal',next:'Normal',quickFormat:true,run:{font:FONT,size:30,bold:true,color:'0A6F8C'},paragraph:{spacing:{before:320,after:120},keepNext:true,outlineLevel:0}},
      {id:'Heading2',name:'Heading 2',basedOn:'Normal',next:'Normal',quickFormat:true,run:{font:FONT,size:25,bold:true,color:'14222E'},paragraph:{spacing:{before:240,after:100},keepNext:true,outlineLevel:1}},
      {id:'Heading3',name:'Heading 3',basedOn:'Normal',next:'Normal',quickFormat:true,run:{font:FONT,size:22,bold:true,color:'55677A'},paragraph:{spacing:{before:200,after:80},keepNext:true,outlineLevel:2}},
    ]},
  numbering:{config:[{reference:'bul',levels:[0,1,2].map(i=>lvl(LevelFormat.BULLET,i))},{reference:'num',levels:[0,1,2].map(i=>lvl(LevelFormat.DECIMAL,i))}]},
  sections:[{properties:{page:{size:{width:PW<PH?PW:PH,height:PW<PH?PH:PW,orientation:wide?PageOrientation.LANDSCAPE:PageOrientation.PORTRAIT},margin:{top:M,bottom:M,left:M,right:M}}},
    headers:{default:new Header({children:[new Paragraph({spacing:{after:80},tabStops:[{type:TabStopType.RIGHT,position:CW}],children:[new ImageRun({type:'png',data:LOGO,transformation:{width:48,height:48},altText:{title:'Logo',description:'Pertama Trading logo',name:'logo'}}),new TextRun({text:'  '+REG.brand,font:FONT,size:20,bold:true,color:'A84F00'}),new TextRun({children:[new Tab()],font:FONT}),new ImageRun({type:'png',data:CLAUDE,transformation:{width:24,height:24},altText:{title:'Claude logo',description:'Claude logo',name:'claude-h'}}),new TextRun({text:'  Made with Claude',font:FONT,size:18,bold:true,color:'55677A'})]})]})},
    footers:{default:new Footer({children:[new Paragraph({alignment:AlignmentType.CENTER,children:[new TextRun({text:`${REG.brand}  |  ${PAGE.title}  |  Version ${PAGE.version}  |  Page `,font:FONT,size:16,color:'55677A'}),new TextRun({children:[PageNumber.CURRENT],font:FONT,size:16,color:'55677A'})]})]})},
    children}]
});
Packer.toBuffer(doc).then(b=>{fs.writeFileSync(outName,b);console.log('wrote',outName)});

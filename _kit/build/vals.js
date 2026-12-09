const fs=require('fs');
const f=process.argv[2];
const s=fs.readFileSync(f,'utf8');
const code=s.match(/<script type="text\/x-dc"[^>]*>([\s\S]*?)<\/script>/)[1];
class DCLogic{constructor(){this.props={};this.state={i:0};}setState(){}}
const C=new Function('DCLogic',code+';return Component;')(DCLogic);
const c=new C(); c.props={}; c.state={i:0};
const v=c.renderVals();
// slides raw data: S array isn't exposed; slides contain spread fields
console.log(JSON.stringify(v,(k,x)=>typeof x==='function'?undefined:x));

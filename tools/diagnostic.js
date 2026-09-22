(async () => {
  const output={events:[],timing:[]};
  for(const [x,y,cx,cy] of Array.from({length:16},(_,mask)=>[1,2,4,8].map((bit,index)=>(mask&bit)?[37,41,11,13][index]:0))){
    const fields={screenX:x,screenY:y,clientX:cx,clientY:cy};
    for(const type of ['MouseEvent','PointerEvent']){
      const e=new window[type]('mousemove',fields);
      output.events.push({type,input:[x,y,cx,cy],equal:Object.fromEntries(Object.keys(fields).map(k=>[k,e[k]===fields[k]]))});
    }
  }
  const readers=[()=>navigator.platform,()=>screen.width,()=>navigator.languages];
  for(const n of [64,128,192]){
    const times=[];
    for(const reader of readers){const start=performance.now();for(let i=0;i<n;i++)reader();times.push(performance.now()-start);}
    output.timing.push({n,times});
  }
  return output;
})()

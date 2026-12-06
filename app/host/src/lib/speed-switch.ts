/** A switch may need an explicit value even in its default state. */
export type SwitchValue = {default:'on'|'off'; env:Record<string,string>; legacy?:Record<string,string>; onEnv?:Record<string,string>};
const has=(entries:Record<string,string>|undefined, env:Record<string,string>|undefined) => !!entries && Object.keys(entries).length > 0 && Object.entries(entries).every(([name,value]) => env?.[name] === value);
export function switchIsOn(sw:SwitchValue, env:Record<string,string>|undefined):boolean {
 if(sw.onEnv && Object.keys(sw.onEnv).some(name=>Object.hasOwn(env??{},name))) return has(sw.onEnv,env);
 return (has(sw.env,env)||has(sw.legacy,env)) !== (sw.default==='on');
}
export function withSwitch(sw:SwitchValue, env:Record<string,string>|undefined, on:boolean):Record<string,string> {
 const next={...(env??{})},write=on !== (sw.default==='on');
 for(const [name,value] of Object.entries(sw.env)) { if(write) next[name]=value; else delete next[name]; }
 if(!write) for(const name of Object.keys(sw.legacy??{})) delete next[name];
 if(on&&sw.onEnv) Object.assign(next,sw.onEnv);
 return next;
}

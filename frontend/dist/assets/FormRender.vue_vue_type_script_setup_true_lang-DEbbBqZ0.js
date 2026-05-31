import{a3 as C,b8 as b,N as W,bq as _}from"./index-DjAC1pTG.js";const F=C({__name:"FormRender",props:{config:{},model:{}},setup(u){const d=(i,e)=>{const t={},c=s=>s.startsWith("{{")&&s.endsWith("}}"),p=s=>s.slice(2,-2).trim();for(const[s,n]of Object.entries(i))if(s==="modelvalue")t.value=e[n],t["onUpdate:value"]=r=>{e[n]=r};else if(["model","v-model"].includes(s))t.modelValue=e[n],t["onUpdate:modelValue"]=r=>{e[n]=r};else if(["show","v-show"].includes(s)){const r=c(n)?p(n):n,o=new Function("model",`with(model) { return ${r} }`)(e);t.style||(t.style={}),t.style.display=o?"":"none"}else if(s.startsWith("model:")||s.startsWith("v-model:")){const r=s.split(":")[1];t[r]=e[n],t[`onUpdate:${r}`]=o=>{e[n]=o}}else if(s.startsWith("on")){if(typeof n=="string"){const r=new Function("model","event",`
            try {
              with(model) {
                return (${n})(event);
              }
            } catch(e) {
              console.error('事件处理函数执行错误:', e);
            }
          `);t[s]=(...o)=>{const[l]=o;return r(e,l)}}}else if(typeof n=="string"&&c(n)){const r=p(n);t[s]=new Function("model",`with(model) { return ${r} }`)(e)}else typeof n=="string"&&n in e?t[s]=e[n]:t[s]=n;return t},y=(i,e,t)=>Array.isArray(i)?i.map(c=>a(c,e,t)):a(i,e,t),a=(i,e,t={})=>{const{component:c,props:p={},content:s=[],slots:n={},html:r,text:o}=i,l=resolveComponent(c),v=d(p,e),m={};for(const[f,x]of Object.entries(n))m[f]=g=>y(x,e,{...t,...g});const w=()=>r?h(l,{innerHTML:typeof r=="string"?r:e[r]}):o?typeof o=="string"?o:e[o]:Array.isArray(s)?s.map(f=>a(f,e,t)):null;return h(l,v,{...m,default:w})};return(i,e)=>(b(),W(_(a(u.config,u.model))))}});export{F as _};

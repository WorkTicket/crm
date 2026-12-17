'use strict';
const crypto=require('crypto');
function same(a,b){return JSON.stringify(a)===JSON.stringify(b);}
function copy(v){return v===undefined?null:JSON.parse(JSON.stringify(v));}
class Operations{
  constructor(store){this.store=store;}
  list(col){return this.store.list(col).map(x=>({id:x.id,...x.data})).sort((a,b)=>String(b.at).localeCompare(String(a.at)));}
  record(changes,title){
    const delta=changes.map(c=>({col:c.col,id:c.id,before:copy(this.store.get(c.col).get(c.id)),after:copy(c.after)})).filter(c=>!same(c.before,c.after));
    if(!delta.length)return null;
    const id=crypto.randomUUID(),rec={title,at:new Date().toISOString(),status:'applied',delta};
    this.store.transaction([...delta.map(c=>({col:c.col,id:c.id,after:c.after})),{col:'history',id,after:rec}]);
    return id;
  }
  undo(id){
    const r=this.store.get('history').get(id);
    if(!r||r.status!=='applied')throw Error('Change is not available to undo');
    for(const c of r.delta)if(!same(copy(this.store.get(c.col).get(c.id)),c.after))throw Error('Record has changed since this operation; undo refused');
    this.store.transaction([...r.delta.map(c=>({col:c.col,id:c.id,after:c.before})),{col:'history',id,after:{...r,status:'undone',undoneAt:new Date().toISOString()}}]);
  }
  propose(body){
    if(!body||!Array.isArray(body.actions)||!body.actions.length||body.actions.length>200)throw Error('Expected 1–200 actions');
    const id=crypto.randomUUID(),rec={title:String(body.source||'Agent').slice(0,80),at:new Date().toISOString(),status:'pending',actions:body.actions};
    this.store.transaction([{col:'proposals',id,after:rec}]);return id;
  }
}
module.exports={Operations};

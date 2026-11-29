export async function api(path, method='GET', data) {
  let response;
  try {
    response = await fetch('/api/'+path,{method,headers:data?{'Content-Type':'application/json'}:{},body:data?JSON.stringify(data):undefined,cache:'no-store'});
  } catch { throw new Error('The workspace is offline. Reconnect and try again.'); }
  const result = await response.json().catch(()=>({}));
  if(!response.ok) throw Object.assign(new Error(result.error || 'The workspace could not save this change. Try again.'),{status:response.status});
  return result;
}
export function makeId() { return crypto.randomUUID?.() || ('gs-'+Date.now()+'-'+Math.random().toString(36).slice(2)); }

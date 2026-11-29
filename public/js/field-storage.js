import {api} from './store.js';

let database;
function openDatabase() {
  if (!database) {
    database = new Promise((resolve, reject) => {
      const request = indexedDB.open('gramsetu-field', 1);
      request.onupgradeneeded = () => {
        for (const name of ['reports', 'inbox', 'settings']) {
          request.result.createObjectStore(name, {keyPath:'id'});
        }
      };
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    }).catch(error => { database = null; throw error; });
  }
  return database;
}
async function run(store, mode, operation) {
  const db = await openDatabase();
  return new Promise((resolve, reject) => {
    const transaction = db.transaction(store, mode);
    const request = operation(transaction.objectStore(store));
    transaction.oncomplete = () => resolve(request.result);
    transaction.onabort = () => reject(transaction.error || new Error('Device storage is unavailable.'));
    transaction.onerror = () => reject(transaction.error);
  });
}
export const put = (store, row) => run(store, 'readwrite', table => table.put(row));
export const get = (store, id) => run(store, 'readonly', table => table.get(id));
export const list = store => run(store, 'readonly', table => table.getAll());
export async function setPaused(paused) {
  await put('settings', {id:'pause-sync', paused});
}
let syncing, requested=false;
export function syncReports() {
  requested=true;
  if (syncing) return syncing;
  syncing = (async()=>{
    while(requested){requested=false;await flush();}
  })().finally(() => {syncing = null;});
  return syncing;
}
async function flush() {
  if (!navigator.onLine || (await get('settings','pause-sync'))?.paused) return;
  for (const report of await list('reports')) {
    if (report.synced) continue;
    const result=await api('mobile/reports', 'POST', {...report.record, type:report.type, scenario:report.scenario, shareConsent:true});
    await put('reports', {...report, record:{...report.record,advice:result.case.advice,symptoms:result.case.symptoms},synced:true,receipt:result.case.harvest?.receipt});
  }
  window.dispatchEvent(new Event('gramsetu-sync'));
}
window.addEventListener('online', () => syncReports().catch(()=>{}));

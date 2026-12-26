// A single IndexedDB transaction commits a checkpoint or a contiguous
// history delta and its cursor together. Never overwrite a newer tab.
function result(request) {
  return new Promise((resolve, reject) => {
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
    request.onblocked = () =>
      reject(Error("Close other reviewer tabs and reload"));
  });
}
export async function openStore() {
  const request = indexedDB.open("bhaashik-review", 1);
  request.onupgradeneeded = () => request.result.createObjectStore("working");
  const db = await result(request);
  db.onversionchange = () => db.close();
  const tx = db.transaction("working");
  const records = tx.objectStore("working");
  const [meta, base, events] = await Promise.all(
    ["meta", "base"]
      .map((k) => result(records.get(k)))
      .concat(result(records.getAll(IDBKeyRange.lowerBound("revision:")))),
  );
  if (meta) {
    if (!base || base.history.length + events.length !== meta.length)
      throw Error("Incomplete autosave");
    for (const h of events) {
      const before = base.rows.slice(h.i, h.i + h.before.length);
      if (JSON.stringify(before) !== JSON.stringify(h.before))
        throw Error("Revision mismatch");
      base.rows.splice(h.i, h.before.length, ...h.after);
      base.history.push(h);
    }
    base.undo = meta.undo;
    base.redo = meta.redo;
  }
  let version = meta?.version;
  let previous = null;
  let length = meta?.length ?? 0;
  let pending = Promise.resolve();
  return {
    cache: meta ? { ...meta, p: base } : null,
    resume(project) {
      previous = project.originals;
    },
    save({ p, name, i, actor }) {
      // The model replaces arrays on commit. Retain this version even if
      // another edit is queued before IndexedDB services this transaction.
      const snapshot = { ...p };
      const task = () =>
        new Promise((resolve, reject) => {
          const transaction = db.transaction("working", "readwrite");
          const store = transaction.objectStore("working");
          const next = crypto.randomUUID();
          let failure;
          transaction.onabort = () =>
            reject(
              failure || transaction.error || Error("Storage write failed"),
            );
          transaction.oncomplete = () => {
            version = next;
            previous = snapshot.originals;
            length = snapshot.history.length;
            resolve();
          };
          const read = store.get("meta");
          read.onsuccess = () => {
            try {
              if (read.result?.version !== version)
                throw Error("Another tab saved a newer revision");
              if (previous !== snapshot.originals) {
                store.clear();
                store.put(snapshot, "base");
              } else {
                for (let j = length; j < snapshot.history.length; j++)
                  store.put(
                    snapshot.history[j],
                    "revision:" + String(j).padStart(12, "0"),
                  );
              }
              store.put(
                {
                  version: next,
                  name,
                  i,
                  actor,
                  length: snapshot.history.length,
                  undo: snapshot.undo,
                  redo: snapshot.redo,
                },
                "meta",
              );
            } catch (e) {
              failure = e;
              transaction.abort();
            }
          };
        });
      pending = pending.then(task, task);
      return pending;
    },
  };
}

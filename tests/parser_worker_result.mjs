import {pathToFileURL} from 'node:url';

const {GlobalKolesaJobs} = await import(pathToFileURL(process.argv[2]).href);
const price = process.argv[3];
const oem = process.argv[4] ?? '06A903023';
const title = `Генератор Volkswagen Golf 4 ALH OEM: ${oem}`;
const cards = [
  ['123', '/a/show/123', title, price],
  ['123', '/a/show/123?ref=duplicate', title, price],
  ['124', '/a/show/124', 'Генератор Volkswagen Golf 4 ALH', ''],
];
globalThis.fetch = async () => new Response('<html></html>', {
  headers: {'content-type': 'text/html'},
});
// Emulate Cloudflare's HTMLRewriter callbacks. The Worker builds every JSON field.
globalThis.HTMLRewriter = class {
  handlers = new Map();
  on(selector, handler) { this.handlers.set(selector, handler); return this; }
  transform(response) {
    for (const [id, href, title, amount] of cards) {
      let end;
      this.handlers.get('.a-card').element({
        getAttribute: () => id,
        onEndTag: callback => { end = callback; },
      });
      this.handlers.get('.a-card a[href]').element({getAttribute: () => href});
      this.handlers.get('.a-card__title').text({text: title});
      this.handlers.get('.a-card__price').text({text: amount});
      this.handlers.get('.a-card__city').text({text: 'Караганда'});
      end();
    }
    return response;
  }
};
const rows = new Map();
const storage = {
  get: async key => rows.get(key),
  put: async (key, value) => rows.set(key, structuredClone(value)),
  transaction: async callback => callback(storage),
};
const jobs = new GlobalKolesaJobs({storage}, {});
const accepted = await jobs.fetch(new Request('https://internal.invalid/job', {
  method: 'POST', body: JSON.stringify({query: 'Golf 4', idempotency_key: 'offline-test'}),
}));
const {job_id} = await accepted.json();
const result = await jobs.fetch(new Request(`https://internal.invalid/job?id=${job_id}&result=1`));
console.log(await result.text());

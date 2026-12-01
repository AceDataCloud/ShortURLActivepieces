const fs = require('node:fs');
const https = require('node:https');
const { isDeepStrictEqual } = require('node:util');
const config = require('./ce-fixture-cases.json');

https.createServer({
  key: fs.readFileSync('/ace-ce-fixture/server.key'),
  cert: fs.readFileSync('/ace-ce-fixture/server.pem'),
}, (req, res) => {
  if (req.method === 'GET' && req.url === '/fixture-health') {
    res.writeHead(200).end('fixture');
    return;
  }
  let body = '';
  req.setEncoding('utf8');
  req.on('data', chunk => { body += chunk; });
  req.on('end', () => {
    let input;
    try { input = JSON.parse(body); } catch { input = undefined; }
    const test = req.method === 'POST' && req.url === config.route &&
      req.headers.authorization === 'Bearer ce-package-fixture-only' &&
      config.cases.find(entry => entry.request !== null && isDeepStrictEqual(entry.request, input));
    const outcome = test ? test.response : { status: 422, body: { error: 'Unexpected fixture request' } };
    fs.appendFileSync('/ace-ce-results/fixture-requests.jsonl', JSON.stringify({
      method: req.method, path: req.url, case: test ? test.name : null, status: outcome.status,
    }) + '\n');
    res.writeHead(outcome.status, { 'content-type': 'application/json' }).end(JSON.stringify(outcome.body));
  });
}).listen(443, '127.0.0.1');

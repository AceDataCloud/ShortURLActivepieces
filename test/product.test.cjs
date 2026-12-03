const { test } = require('node:test');
const assert = require('node:assert/strict');
const { httpClient } = require('../dist/src/lib/secure-http.js');
const { shortenUrl } = require('../dist/src/lib/actions/short-url.js');
const auth = { secret_text: 'fixture-only-key' };
const destinationUrl = 'https://example.org/article?view=full#start';
const shortUrl = 'https://surl.id/fixture';

test('shortens the exact URL once and returns the short link', async t => {
  const mock = t.mock.method(httpClient,'sendRequest',async () => ({ status:200,body:{success:true,data:{url:shortUrl}} }));
  assert.deepEqual(await shortenUrl.run({auth,propsValue:{destinationUrl}}),{shortUrl});
  assert.equal(mock.mock.callCount(),1);
  assert.equal(mock.mock.calls[0].arguments[0].url,'https://api.acedata.cloud/shorturl');
  assert.deepEqual(mock.mock.calls[0].arguments[0].body,{content:destinationUrl});
});

test('rejects invalid URLs before a request', async t => {
  const mock = t.mock.method(httpClient,'sendRequest',async () => assert.fail('Unexpected request'));
  for (const bad of ['file:///tmp/fixture','https://user:pass@example.org/','https://example.org/query string']) {
    await assert.rejects(shortenUrl.run({auth,propsValue:{destinationUrl:bad}}),/absolute HTTP or HTTPS/);
  }
  assert.equal(mock.mock.callCount(),0);
});

test('rejects a malformed result or rate limit without replay', async t => {
  const mock = t.mock.method(httpClient,'sendRequest',async () => ({status:200,body:{success:true,data:{url:'file:///tmp/fixture'}}}));
  await assert.rejects(shortenUrl.run({auth,propsValue:{destinationUrl}}),/valid short link/);
  mock.mock.mockImplementation(async () => { throw new Error('Ace Data Cloud HTTP 429.'); });
  await assert.rejects(shortenUrl.run({auth,propsValue:{destinationUrl}}),/HTTP 429/);
  assert.equal(mock.mock.callCount(),2);
});

test('a provider failure or missing URL does not become a short link', async t => {
  const mock = t.mock.method(httpClient, 'sendRequest', async () => ({ status: 200, body: { success: false, error: 'private' } }));
  await assert.rejects(shortenUrl.run({ auth, propsValue: { destinationUrl } }), error => {
    assert.match(error.message, /did not return a short link/);
    assert.doesNotMatch(error.message, /private/);
    return true;
  });
  mock.mock.mockImplementation(async () => ({ status: 200, body: { success: true, data: {} } }));
  await assert.rejects(shortenUrl.run({ auth, propsValue: { destinationUrl } }), /valid short link/);
  assert.equal(mock.mock.callCount(), 2);
});

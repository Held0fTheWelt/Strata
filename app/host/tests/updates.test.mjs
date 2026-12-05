import test from 'node:test';
import assert from 'node:assert/strict';
import { checkComponentUpdates, checkUpdates } from '../server/updates.mjs';
import { createControl } from '../server/control-runtime.mjs';
const installed = { appVersion: '0.1.0', engineVersion: 'strata-engine 0.1.0' };
const response = releases => async () => ({ ok: true, json: async () => releases });
const release = (tag, extra = {}) => ({ tag_name: tag, html_url: `https://github.com/Held0fTheWelt/Strata/releases/tag/${tag}`, ...extra });

test('release checks compare stable versions and preserve installer capability truth', async () => {
  const result = await checkUpdates(installed, response([release('v0.1.0'), release('v0.2.0'), release('v0.3.0', { prerelease: true }), release('v0.4.0', { draft: true })]));
  assert.equal(result.strata.status, 'available');
  assert.equal(result.strata.latestVersion, 'v0.2.0');
  assert.equal(result.strata.canInstall, false);
  assert.equal(result.engine.status, 'unavailable');
  assert.equal(result.engine.canInstall, false);
  assert.equal((await checkUpdates(installed, response([release('v0.1.0')]))).strata.status, 'current');
});
test('empty, failed and unknown release checks never claim up to date', async () => {
  assert.equal((await checkUpdates(installed, response([]))).strata.status, 'no-releases');
  assert.equal((await checkUpdates(installed, async () => ({ ok: false, status: 403 }))).strata.status, 'error');
  assert.equal((await checkUpdates({ ...installed, appVersion: 'development' }, response([release('v0.2.0')]))).strata.status, 'unavailable');
  assert.equal((await checkUpdates(installed, response({ invalid: true }))).strata.status, 'error');
});
test('release content cannot inject an external or script update link', async () => {
  const result = await checkUpdates(installed, response([release('v0.2.0', { html_url: 'javascript:alert(1)' })]));
  assert.equal(result.strata.status, 'available');
  assert.equal(result.strata.releaseUrl, undefined);
});

test('offline, "Check for updates" says there is no internet connection instead of "fetch failed"', async () => {
  const offline = async () => { throw Object.assign(new TypeError('fetch failed'), { cause: Object.assign(new Error('getaddrinfo ENOTFOUND api.github.com'), { code: 'ENOTFOUND' }) }); };
  const result = await checkUpdates(installed, offline);
  assert.equal(result.strata.status, 'error');
  assert.equal(result.strata.message, "No internet connection. Try again when you're online.");
  for (const reason of ['EAI_AGAIN', 'ECONNREFUSED', 'ENETUNREACH']) {
    const r = await checkUpdates(installed, async () => { throw Object.assign(new Error('connect failed'), { code: reason }); });
    assert.equal(r.strata.message, "No internet connection. Try again when you're online.", reason);
  }
  // a slow or broken server is not "offline"
  const slow = await checkUpdates(installed, async () => { throw Object.assign(new Error('The operation was aborted due to timeout'), { name: 'TimeoutError' }); });
  assert.equal(slow.strata.message, 'The release check timed out. Try again.');
});

test('the fork desktop does not consult the upstream component updater', async () => {
  const component = createControl({
    control: { bundle: { version: '0.1.75.0' } },
    env: { STRATA_FORK_DESKTOP: '1' },
    run: async () => assert.fail('the installed component updater must not run'),
  });
  const result = await checkComponentUpdates({
    control: component,
    appUpdater: { check: async () => ({ available: false, unavailableReason: 'No fork signing key' }) },
    appVersion: '0.2.28',
  });
  assert.equal(result.strata.canInstall, false);
  assert.equal(result.strata.status, 'unavailable');
  assert.equal(result.strata.message, 'No fork signing key');
  assert.equal(result.engine.canInstall, false);
  await assert.rejects(component.update(), { code: 'fork_component_updates_pinned' });
  assert.deepEqual(await component.update({ engine: false }), { ok: true, results: [] });
});

test('release discovery asks GitHub for the fork repository', async () => {
  await checkUpdates(installed, async url => {
    assert.equal(new URL(url).pathname, '/repos/Held0fTheWelt/Strata/releases');
    return { ok: true, json: async () => [] };
  });
});

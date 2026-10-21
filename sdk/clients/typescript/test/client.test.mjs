import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import { BridgeClient, decodeJson, encodeJson, RemoteCompletionUnknown, ResultTooLargeError, RpcError } from '../dist/index.js';

async function endpoint(t, handler) {
  const calls = [];
  const server = createServer(async (req, res) => {
    let text = '';
    for await (const chunk of req) text += chunk.toString('utf8');
    const request = decodeJson(text); calls.push({ request, text });
    try {
      const answer = await handler(request, res);
      if (answer === undefined) return;
      res.writeHead(200, { 'Content-Type': 'application/json' });
      res.end(typeof answer === 'string' ? answer : encodeJson({ jsonrpc: '2.0', id: request.id, ...answer }));
    } catch (error) {
      res.writeHead(500); res.end(String(error));
    }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise(resolve => { server.closeAllConnections(); server.close(resolve); }));
  return { url: `http://127.0.0.1:${server.address().port}/`, calls };
}
const error = (code, message = 'refused') => ({ error: { code, message } });

test('portable signed64 codec, duplicate rejection and local numeric admission', async t => {
  for (const value of [-(1n << 63n), -9007199254740993n, 9007199254740993n, (1n << 63n) - 1n]) {
    assert.equal(encodeJson({ value }), `{"value":${value}}`);
    assert.equal(decodeJson(encodeJson({ value })).value, value);
  }
  assert.deepEqual(decodeJson('{"i":42,"f":1.25,"e":1e3,"nil":null,"b":false,"text":"测试😀"}'),
    { i: 42, f: 1.25, e: 1000, nil: null, b: false, text: '测试😀' });
  for (const value of [NaN, Infinity, 9007199254740992, 1n << 63n, -(1n << 63n) - 1n, undefined, new Date()])
    assert.throws(() => encodeJson(value));
  assert.throws(() => decodeJson('{"x":1,"x":2}'));
  assert.throws(() => decodeJson('{"n":1e999}'));
  assert.throws(() => decodeJson('{"n":9223372036854775808}'));
  const cyclic = {}; cyclic.self = cyclic; assert.throws(() => encodeJson(cyclic));
  const ep = await endpoint(t, request => ({ result: request.params.value }));
  const client = new BridgeClient(ep);
  await assert.rejects(client.rpc('test', { value: 9007199254740992 }), RangeError);
  assert.equal(ep.calls.length, 0);
  assert.equal(await client.rpc('test', { value: 9007199254740993n }), 9007199254740993n);
  assert.match(ep.calls[0].text, /"value":9007199254740993/);
  await client.close();
});

test('one native invocation, complete pages, smaller cached retry and no silent gaps', async t => {
  const values = Array.from({ length: 80 }, (_, i) => [i, i / 4]);
  const ep = await endpoint(t, q => {
    if (q.method === 'bridge.call') {
      assert.equal(q.params.retainResult, true); return { result: { __result__: 17 } };
    }
    if (q.method === 'bridge.result.read') {
      const offset = q.params.offset ?? 0, limit = q.params.limit ?? 32;
      if (offset === 32 && limit > 8) return error(-32006);
      return { result: { value: values.slice(offset, offset + limit), count: values.length, offset } };
    }
    if (q.method === 'bridge.result.free') return { result: { freed: true } };
    throw Error('unexpected operation');
  });
  const client = new BridgeClient(ep);
  assert.deepEqual(await client.call('PitchControlCurve.getPoints', [], 9), values);
  assert.equal(ep.calls.filter(x => x.request.method === 'bridge.call').length, 1);
  assert.deepEqual(ep.calls.filter(x => x.request.params.offset === 32).map(x => x.request.params.limit), [32, 16, 8]);
  assert.deepEqual(client.ownedResults, []);
  await client.close();
});

test('oversized dictionary keeps cursor for explicit path without repeating mutation', async t => {
  const ep = await endpoint(t, q => {
    if (q.method === 'bridge.call') return { result: { __result__: 19 } };
    if (q.method === 'bridge.result.read') {
      if (q.params.path[0] === 'known') return { result: { value: { __result__: 777, text: '完整', pendingRemoteCompletion: true } } };
      return error(q.params.limit === 1 ? -32602 : -32006);
    }
    if (q.method === 'bridge.result.free') return { result: { freed: true } };
    throw Error('unexpected operation');
  });
  const client = new BridgeClient(ep);
  await assert.rejects(client.call('Note.getAttributes', [], 5), e => e instanceof ResultTooLargeError && e.cursor === 19);
  assert.deepEqual(client.ownedResults, [19]);
  assert.deepEqual(await client.readResult(19, ['known']),
    { value: { __result__: 777, text: '完整', pendingRemoteCompletion: true } });
  assert.equal(client.pendingRemoteCompletion, false);
  assert.deepEqual(client.ownedResults, [19]); // metadata's __result__ is not a cursor publication
  await client.freeResult(19);
  assert.equal(ep.calls.filter(x => x.request.method === 'bridge.call').length, 1);
  await client.close();
});

test('published nested model owners survive cursor release and are independently freed', async t => {
  let cursor = 0;
  const ep = await endpoint(t, q => {
    if (q.method === 'bridge.call') return { result: { __result__: ++cursor } };
    if (q.method === 'bridge.result.read') return { result: cursor === 1
      ? { value: [{ __handle__: 8, __type__: 'Project' }, { nested: { __handle__: 9 } }], count: 2, offset: 0 }
      : { value: 11 } };
    if (q.method === 'bridge.result.free' || q.method === 'bridge.free') return { result: { freed: true } };
    throw Error('unexpected operation');
  });
  const client = new BridgeClient(ep);
  const models = await client.call('Project.getTrack', [1], 1);
  assert.deepEqual(client.ownedHandles, [8, 9]);
  assert.deepEqual(client.ownedResults, []);
  assert.equal(await client.call('Project.getNumTracks', [], models[0]), 11);
  await client.free(models[0]); await client.close();
  assert.deepEqual(ep.calls.filter(x => x.request.method === 'bridge.free').map(x => x.request.params.handle), [8, 9]);
});

test('owned session cleans new owners before finish, active caller session is preserved', async t => {
  let active = false, next = 0;
  const ep = await endpoint(t, q => {
    if (q.method === 'session.status') return { result: { active } };
    if (q.method === 'session.begin') { active = true; return { result: { ok: true } }; }
    if (q.method === 'session.finish') { active = false; return { result: { ok: true } }; }
    if (q.method === 'bridge.callback.create') return { result: { __handle__: ++next, __type__: 'ScriptCallback' } };
    if (q.method === 'bridge.callback.poll') return { result: { events: [{ argc: 1, arg1: 9007199254740993n }], dropped: 0 } };
    if (q.method === 'bridge.free') return { result: { freed: true } };
    throw Error('unexpected operation');
  });
  const client = new BridgeClient(ep);
  await client.session(async c => {
    const callback = await c.createCallback();
    assert.equal((await c.pollCallback(callback)).events[0].arg1, 9007199254740993n);
  });
  assert.deepEqual(ep.calls.map(x => x.request.method),
    ['session.status', 'session.begin', 'bridge.callback.create', 'bridge.callback.poll', 'bridge.free', 'session.status', 'session.finish', 'session.status']);
  active = true;
  const previous = await client.createCallback();
  const start = ep.calls.length;
  await client.session(async c => { await c.createCallback(); });
  assert.deepEqual(ep.calls.slice(start).map(x => x.request.method), ['session.status', 'bridge.callback.create', 'bridge.free']);
  assert.deepEqual(client.ownedHandles, [previous.__handle__]);
  await client.close(); assert.equal(active, true);
});

test('session preserves body failure and cleans known owners', async t => {
  const ep = await endpoint(t, q => ({ result: q.method === 'session.status' ? { active: false }
    : q.method === 'bridge.callback.create' ? { __handle__: 1, __type__: 'ScriptCallback' } : { ok: true, freed: true } }));
  const client = new BridgeClient(ep), failure = new Error('consumer failure');
  await assert.rejects(client.session(async c => { await c.createCallback(); throw failure; }), e => e === failure);
  assert.deepEqual(client.ownedHandles, []); await client.close();
});

test('native finish inside scope does not submit a second finish', async t => {
  let active = false;
  const ep = await endpoint(t, q => {
    if (q.method === 'session.status') return { result: { active } };
    if (q.method === 'session.begin') { active = true; return { result: { ok: true } }; }
    if (q.method === 'bridge.call') {
      assert.equal(q.params.method, 'SV.finish'); active = false;
      return { result: { __result__: 3 } };
    }
    if (q.method === 'bridge.result.read') return { result: { value: null } };
    if (q.method === 'bridge.result.free') return { result: { freed: true } };
    throw Error(`Unexpected follow-up: ${q.method}`);
  });
  const client = new BridgeClient(ep);
  await client.session(async c => { assert.equal(await c.call('SV.finish'), null); });
  assert.equal(client.pendingRemoteCompletion, false);
  assert.deepEqual(client.ownedResults, []);
  assert.deepEqual(ep.calls.map(x => x.request.method), ['session.status', 'session.begin', 'bridge.call',
    'bridge.result.read', 'bridge.result.free', 'session.status']);
  await client.close();
});

test('known begin/finish refusal does not latch unknown completion', async t => {
  for (const refused of ['session.begin', 'session.finish']) await t.test(refused, async t => {
    let active = false;
    const ep = await endpoint(t, q => {
      if (q.method === 'session.status') return { result: { active } };
      if (q.method === refused) return { result: { ok: false, commits: 25 } };
      active = q.method === 'session.begin'; return { result: { ok: true } };
    });
    const client = new BridgeClient(ep);
    await assert.rejects(client.session(async () => { assert.equal(refused, 'session.finish'); }), /Host refused/);
    assert.equal(client.pendingRemoteCompletion, false);
    assert.equal(typeof (await client.rpc('session.status')).active, 'boolean');
  });
});

test('whole native call/page/free operations are serialized', async t => {
  let cursor = 0;
  const ep = await endpoint(t, async q => {
    await new Promise(resolve => setTimeout(resolve, 2));
    if (q.method === 'bridge.call') return { result: { __result__: ++cursor } };
    if (q.method === 'bridge.result.read') return { result: { value: q.params.handle } };
    return { result: { freed: true } };
  });
  const client = new BridgeClient(ep);
  assert.deepEqual(await Promise.all([client.call('SV.blackKey', [61]), client.call('SV.blackKey', [62])]), [1, 2]);
  assert.deepEqual(ep.calls.map(x => x.request.method), ['bridge.call', 'bridge.result.read', 'bridge.result.free',
    'bridge.call', 'bridge.result.read', 'bridge.result.free']);
  await client.close();
});

test('malformed frames and pending completion permanently block follow-up, including cleanup', async t => {
  const cases = [
    q => JSON.stringify({ jsonrpc: '2.0', id: q.id + 1, result: true }),
    q => `{"jsonrpc":"2.0","id":${q.id},"result":1,"result":2}`,
    q => JSON.stringify({ jsonrpc: '2.0', id: q.id, result: true, error: { code: -1, message: 'bad' } }),
    () => '{broken',
    () => error(-32001, 'GUI timeout'),
    () => ({ error: { code: -32000, message: 'pending', data: { pendingRemoteCompletion: true } } })
  ];
  for (const handler of cases) await t.test(String(cases.indexOf(handler)), async t => {
    const ep = await endpoint(t, handler), client = new BridgeClient(ep);
    await assert.rejects(client.rpc('test'), RemoteCompletionUnknown);
    assert.equal(client.pendingRemoteCompletion, true);
    await assert.rejects(client.rpc('bridge.free', { handle: 1 }), RemoteCompletionUnknown);
    await assert.rejects(client.close(), RemoteCompletionUnknown);
    assert.equal(ep.calls.length, 1);
  });
});

test('transport timeout does not retry or send scope cleanup', async t => {
  let entered;
  const observed = new Promise(resolve => { entered = resolve; });
  const ep = await endpoint(t, q => {
    if (q.method === 'session.status') return { result: { active: false } };
    if (q.method === 'session.begin') return { result: { ok: true } };
    entered(); return undefined;
  });
  const client = new BridgeClient({ ...ep, timeoutMs: 150 });
  const action = client.session(c => c.rpc('mutation'));
  await observed; await assert.rejects(action, RemoteCompletionUnknown);
  await assert.rejects(client.close(), RemoteCompletionUnknown);
  assert.deepEqual(ep.calls.map(x => x.request.method), ['session.status', 'session.begin', 'mutation']);
});

test('normal RPC refusal preserves usability and never retries native method', async t => {
  let attempt = 0;
  const ep = await endpoint(t, () => ++attempt === 1 ? error(-32602) : { result: true });
  const client = new BridgeClient(ep);
  await assert.rejects(client.rpc('bad'), e => e instanceof RpcError && e.code === -32602);
  assert.equal(client.pendingRemoteCompletion, false);
  assert.equal(await client.rpc('good'), true); assert.equal(ep.calls.length, 2); await client.close();
});

test('one oversized array element retains cursor and supports a narrower path', async t => {
  const ep = await endpoint(t, q => {
    if (q.method === 'bridge.call') return { result: { __result__: 51 } };
    if (q.method === 'bridge.result.read') {
      if (q.params.path.length) return { result: { value: 'selected' } };
      return error(-32006);
    }
    return { result: { freed: true } };
  });
  const client = new BridgeClient(ep);
  await assert.rejects(client.call('Note.getAttributes', [], 3), e => e instanceof ResultTooLargeError && e.cursor === 51);
  assert.deepEqual(client.ownedResults, [51]);
  assert.deepEqual(await client.readResult(51, [0, 'known']), { value: 'selected' });
  await client.freeResult(51); await client.close();
  assert.equal(ep.calls.filter(x => x.request.method === 'bridge.call').length, 1);
});

test('partial model publication is tracked before malformed page stops all follow-ups', async t => {
  const ep = await endpoint(t, q => q.method === 'bridge.call' ? { result: { __result__: 52 } }
    : { result: { value: [{ __handle__: 71 }], count: 0, offset: 0 } });
  const client = new BridgeClient(ep);
  await assert.rejects(client.call('NoteGroup.getNotes', [], 2), RemoteCompletionUnknown);
  assert.deepEqual(client.ownedHandles, [71]); assert.deepEqual(client.ownedResults, [52]);
  await assert.rejects(client.close(), RemoteCompletionUnknown);
  assert.equal(ep.calls.length, 2);
});

test('failed cursor release is not automatically retried by call', async t => {
  let releases = 0;
  const ep = await endpoint(t, q => {
    if (q.method === 'bridge.call') return { result: { __result__: 53 } };
    if (q.method === 'bridge.result.read') return { result: { value: true } };
    if (++releases === 1) return error(-32000);
    return { result: { freed: true } };
  });
  const client = new BridgeClient(ep);
  await assert.rejects(client.call('SV.blackKey', [61]), RpcError);
  assert.equal(releases, 1); assert.deepEqual(client.ownedResults, [53]);
  await client.freeResult(53); assert.equal(releases, 2); await client.close();
});

test('malformed callback and boolean error code are protocol failures', async t => {
  for (const result of [{ __type__: 'ScriptCallback' }, { __type__: 'ScriptCallback', __handle__: true }])
    await t.test(JSON.stringify(result), async t => {
      const ep = await endpoint(t, () => ({ result })), client = new BridgeClient(ep);
      await assert.rejects(client.createCallback(), RemoteCompletionUnknown);
      assert.equal(client.pendingRemoteCompletion, true); assert.equal(ep.calls.length, 1);
    });
  const ep = await endpoint(t, () => ({ error: { code: true, message: 'invalid' } })), client = new BridgeClient(ep);
  await assert.rejects(client.rpc('bad'), RemoteCompletionUnknown);
});

test('scope preserves both consumer and known cleanup failures', async t => {
  let active = false;
  const ep = await endpoint(t, q => {
    if (q.method === 'session.status') return { result: { active } };
    if (q.method === 'session.begin') { active = true; return { result: { ok: true } }; }
    if (q.method === 'session.finish') { active = false; return { result: { ok: true } }; }
    if (q.method === 'bridge.callback.create') return { result: { __handle__: 7, __type__: 'ScriptCallback' } };
    return error(-32000, 'known cleanup refusal');
  });
  const client = new BridgeClient(ep), failure = new Error('consumer');
  await assert.rejects(client.session(async c => {
    await c.createCallback(); await assert.rejects(c.close(), /scope/); throw failure;
  }), e => e instanceof AggregateError && e.errors[0] === failure && e.errors[1] instanceof AggregateError);
  assert.equal(active, false); assert.equal(client.pendingRemoteCompletion, false);
  assert.deepEqual(client.ownedHandles, [7]);
});

test('replays actual captured native wide integer and208-point pages', async t => {
  const fixture = JSON.parse(await readFile(new URL('./fixtures/native-frames.json', import.meta.url), 'utf8'));
  const expected = fixture.curve.pages.flatMap(p => decodeJson(p.response).result.value);
  const ep = await endpoint(t, q => {
    if (q.method === 'native.wide') return fixture.wide.response.replace(/"id":\d+/, `"id":${q.id}`);
    if (q.method === 'bridge.call') return { result: { __result__: 2049 } };
    if (q.method === 'bridge.result.read') {
      const offset = q.params.offset ?? 0;
      const page = fixture.curve.pages.find(p => p.request.params.offset === offset);
      assert.ok(page); return page.response.replace(/"id":\d+/, `"id":${q.id}`);
    }
    return { result: { freed: true } };
  });
  const client = new BridgeClient(ep);
  assert.equal(await client.rpc('native.wide'), 9007199254740993n);
  const actual = await client.call('PitchControlCurve.getPoints', [], 1541);
  assert.equal(actual.length, 208); assert.deepEqual(actual, expected);
  assert.equal(ep.calls.filter(x => x.request.method === 'bridge.call').length, 1);
  await client.close();
});

import assert from "node:assert/strict";
import test from "node:test";

import {
  ContinuationIdentityStore,
  DEFAULT_MAX_CONTINUATION_IDENTITIES,
} from "../server/dist/context/continuation-identity-store.js";

// continuation 身份存储：有界、带 TTL、按**写入**新旧淘汰。
//
// 这些断言锁定收敛前 harmony-plan / lyric-align / quantize-plan 三处共有的机制。
// 最容易被误改的一条是最后那组：get 不刷新淘汰顺序，它不是访问型 LRU。

function createStore(options = {}) {
  let current = options.start ?? 1000;
  const store = new ContinuationIdentityStore({
    now: () => current,
    ...(options.maxEntries ? { maxEntries: options.maxEntries } : {}),
  });
  return { store, advanceTo: (value) => { current = value; }, nowValue: () => current };
}

test("prune deletes an entry whose expiresAt equals now", () => {
  // 边界是 <=，不是 <：expiresAt 恰好等于 now 即视为过期。
  const { store, advanceTo } = createStore();
  assert.equal(store.remember("k", { a: 1 }, 2000), true);
  advanceTo(2000);
  store.prune();
  assert.equal(store.get("k"), null);
  assert.equal(store.size, 0);
});

test("prune keeps an entry that has not expired yet", () => {
  const { store, advanceTo } = createStore();
  store.remember("k", { a: 1 }, 2000);
  advanceTo(1999);
  store.prune();
  assert.deepEqual(store.get("k"), { a: 1, expiresAt: 2000 });
});

test("prune only removes the expired subset", () => {
  const { store, advanceTo } = createStore();
  store.remember("early", { n: 1 }, 1500);
  store.remember("late", { n: 2 }, 3000);
  advanceTo(2000);
  store.prune();
  assert.equal(store.get("early"), null);
  assert.deepEqual(store.get("late"), { n: 2, expiresAt: 3000 });
});

test("remember refuses an already-expired or non-finite expiresAt", () => {
  const { store } = createStore();
  assert.equal(store.remember("equal", { a: 1 }, 1000), false, "expiresAt === now is expired");
  assert.equal(store.remember("past", { a: 1 }, 999), false);
  assert.equal(store.remember("nan", { a: 1 }, NaN), false);
  assert.equal(store.remember("inf", { a: 1 }, Infinity), false);
  assert.equal(store.size, 0);
});

test("remember refreshes write order for an existing key", () => {
  // 重复 remember 必须把该 key 移到末尾，否则它会被当成最早写入项先淘汰。
  const { store } = createStore({ maxEntries: 2 });
  store.remember("a", { v: 1 }, 5000);
  store.remember("b", { v: 2 }, 5000);
  store.remember("a", { v: 3 }, 5000); // a 移到末尾，b 变成最早
  store.remember("c", { v: 4 }, 5000); // 触发淘汰

  assert.equal(store.get("b"), null, "b was the oldest write and must be evicted");
  assert.deepEqual(store.get("a"), { v: 3, expiresAt: 5000 });
  assert.deepEqual(store.get("c"), { v: 4, expiresAt: 5000 });
});

test("the 257th entry evicts the earliest write", () => {
  const { store } = createStore();
  assert.equal(DEFAULT_MAX_CONTINUATION_IDENTITIES, 256);

  for (let index = 0; index < DEFAULT_MAX_CONTINUATION_IDENTITIES; index += 1) {
    store.remember(`k${index}`, { index }, 5000);
  }
  assert.equal(store.size, 256);
  assert.deepEqual(store.get("k0"), { index: 0, expiresAt: 5000 });

  store.remember("k256", { index: 256 }, 5000);

  assert.equal(store.size, 256, "the store stays bounded");
  assert.equal(store.get("k0"), null, "the earliest write is evicted");
  assert.deepEqual(store.get("k1"), { index: 1, expiresAt: 5000 });
  assert.deepEqual(store.get("k256"), { index: 256, expiresAt: 5000 });
});

test("get does NOT refresh eviction order", () => {
  // 这是与访问型 LRU 的关键区别。读取 a 之后它仍然是最早写入项，
  // 因此下一次插入必须淘汰 a 而不是 b。
  const { store } = createStore({ maxEntries: 2 });
  store.remember("a", { v: 1 }, 5000);
  store.remember("b", { v: 2 }, 5000);

  assert.deepEqual(store.get("a"), { v: 1, expiresAt: 5000 }, "read a repeatedly");
  assert.deepEqual(store.get("a"), { v: 1, expiresAt: 5000 });

  store.remember("c", { v: 3 }, 5000);

  assert.equal(store.get("a"), null, "reading a must not have rescued it from eviction");
  assert.deepEqual(store.get("b"), { v: 2, expiresAt: 5000 });
});

test("get tolerates a null or non-string key", () => {
  // harmony 的 continuationIdentityKey 在 trackIndex/groupIndex 缺失时返回 null，
  // 收敛前调用方靠 `key ? map.get(key) : null` 兜住；这里内建同样的宽容。
  const { store } = createStore();
  store.remember("k", { a: 1 }, 5000);
  assert.equal(store.get(null), null);
  assert.equal(store.get(undefined), null);
  assert.equal(store.get(42), null);
});

test("remember stores the caller's payload verbatim alongside expiresAt", () => {
  // 载荷形状是领域自定义的，存储层不解释也不校验其字段。
  const { store } = createStore();
  store.remember(
    "k",
    { targetGroupUuid: "uuid-1", startNoteIndexInGroup: 3, noteStructureDigest: "abc" },
    5000
  );
  assert.deepEqual(store.get("k"), {
    targetGroupUuid: "uuid-1",
    startNoteIndexInGroup: 3,
    noteStructureDigest: "abc",
    expiresAt: 5000,
  });
});

test("the constructor validates its inputs", () => {
  assert.throws(() => new ContinuationIdentityStore(), TypeError);
  assert.throws(() => new ContinuationIdentityStore({ now: 5 }), TypeError);
  assert.throws(
    () => new ContinuationIdentityStore({ now: () => 0, maxEntries: 0 }),
    TypeError
  );
  assert.throws(
    () => new ContinuationIdentityStore({ now: () => 0, maxEntries: 1.5 }),
    TypeError
  );
});

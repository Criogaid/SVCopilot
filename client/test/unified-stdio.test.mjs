import assert from 'node:assert/strict';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { Client } from '../node_modules/@modelcontextprotocol/sdk/dist/esm/client/index.js';
import { StdioClientTransport } from '../node_modules/@modelcontextprotocol/sdk/dist/esm/client/stdio.js';

for (const entry of ['../dist/index.js', '../dist/visual-pitch/mcp.js']) {
  test(`the ${entry} entry serves music workflows and selection editing together`, async (t) => {
    const client = new Client({ name: 'music-discovery', version: '1' });
    const transport = new StdioClientTransport({ command: process.execPath, args: [fileURLToPath(new URL(entry, import.meta.url))], stderr: 'pipe' });
    t.after(() => client.close());
    await client.connect(transport);
    const names = (await client.listTools()).tools.map((tool) => tool.name);
    for (const name of ['edit_selected_pitch', 'sv_read', 'sv_plan', 'sv_edit', 'sv_audition', 'sv_describe']) assert.ok(names.includes(name), name);
    const catalog = JSON.parse((await client.readResource({ uri: 'svcopilot://operations' })).contents[0].text);
    const operations = new Set(catalog.facades.flatMap((row) => row.operations.map((op) => op.operation)));
    for (const op of ['align_lyrics', 'generate_harmony', 'quantize_notes', 'edit_phrase', 'restructure_notes', 'patch_parameter_curves', 'get_voice_profile', 'clone_track', 'start', 'get', 'stop', 'restore', 'search_api', 'describe_api']) assert.ok(operations.has(op), op);
    for (const op of ['root', 'call', 'index', 'free']) assert.equal(operations.has(op), false, op);
    const schemas = await client.callTool({ name: 'sv_describe', arguments: { operations: ['edit_phrase', 'align_lyrics'] } });
    assert.deepEqual(schemas.structuredContent.data.operations.map((op) => op.operation).sort(), ['align_lyrics', 'edit_phrase']);
  });
}

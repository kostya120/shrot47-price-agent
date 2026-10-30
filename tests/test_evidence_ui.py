"""Run the actual evidence renderer with hostile data and a strict DOM stub."""

import shutil
import subprocess

import pytest

from src.api.main import web_ui


async def test_evidence_is_text_and_only_http_links_are_created():
    node = shutil.which("node")
    if not node:
        pytest.fail("Node.js is required for the UI security regression test")
    html = (await web_ui()).body.decode()
    start = html.index("                // Update evidence")
    end = html.index("                // Handle ambiguous variants", start)
    script = html[start:end]
    harness = r"""
const assert = require('node:assert/strict');
class Element {
    constructor(tag) { this.tag = tag; this.children = []; }
    set innerHTML(_) { throw new Error('Untrusted HTML insertion'); }
    append(...items) { this.children.push(...items); }
    appendChild(item) { this.children.push(item); }
    replaceChildren() { this.children = []; }
}
const root = new Element('root');
const document = {getElementById: () => root, createElement: tag => new Element(tag)};
const attack = '<img src=x onerror=alert(1)>';
const data = {evidence_items: [
    {source: attack, quote: attack, url: 'javascript:alert(1)'},
    {source: 'safe', quote: attack, url: 'https://example.com/" onmouseover="alert(1)'},
    {source: 'safe', quote: attack, url: 'data:text/html,<script>alert(1)</script>'},
]};
const source = require('node:fs').readFileSync(0, 'utf8');
new Function('data', 'document', source)(data, document);
assert.equal(root.children.length, 3);
assert.equal(root.children[0].children[0].textContent, attack);
assert.equal(root.children[0].children[1].textContent, attack);
assert.equal(root.children[0].children.length, 2);
assert.equal(root.children[2].children.length, 2);
const link = root.children[1].children[2];
assert.equal(link.tag, 'a');
assert.equal(new URL(link.href).protocol, 'https:');
assert.equal(link.rel, 'noopener noreferrer');
"""
    result = subprocess.run([node, "-e", harness], input=script, text=True, capture_output=True)
    assert result.returncode == 0, result.stderr

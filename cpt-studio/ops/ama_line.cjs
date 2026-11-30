'use strict';
/*
 * Release 3.1 (R4-7): the AMA's line as studio/ama.py writes it - its one constant, AMA_LINE, one plain string literal
 * on one line - read, never copied, by the customer page's dev preview (ops/dev_preview_server.cjs: what the site's
 * {% ama_line %} prints) and by the walk (ops/walk.cjs: what the deployed site must print - the refutation of release
 * 3.1, regress-2). One reader, so the two cannot drift apart.
 */
const fs = require('node:fs');
const path = require('node:path');

const SOURCE = path.join(__dirname, '..', 'studio', 'ama.py');
const LITERAL = /^AMA_LINE = (['"])((?:(?!\1)[^\\\n])+)\1$/m;

// The line, read from ``file`` (studio/ama.py); an error when it is not one plain string literal on one line there.
function readAmaLine(file = SOURCE) {
  const found = LITERAL.exec(fs.readFileSync(file, 'utf8'));
  if (!found) throw new Error(`${file}: AMA_LINE is not one plain string literal on one line`);
  return found[2];
}

module.exports = { readAmaLine, SOURCE, LITERAL };

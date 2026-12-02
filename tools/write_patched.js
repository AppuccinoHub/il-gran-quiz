#!/usr/bin/env node
/* Write patched boards/alts/bank back into teacher.html, student.html, and bank.js */
const fs = require('fs');
const vm = require('vm');
const ROOT = '/workspace/il-gran-quiz';
const d = JSON.parse(fs.readFileSync('/tmp/igq-patched.json', 'utf8'));
const helpCtx = { window: {} };
vm.runInNewContext(fs.readFileSync(ROOT + '/help.js', 'utf8'), helpCtx);
const H = helpCtx.window.IGQHelp;

function fill(cl) {
  if (!cl) return cl;
  if (!cl.h || !Array.isArray(cl.w) || cl.w.length < 2) H.ensure(cl);
  if (!cl.h) cl.h = 'Think about the grammar or vocabulary you have practiced.';
  if (!Array.isArray(cl.w)) cl.w = [];
  const ans = String(cl.a || '').trim().toLowerCase();
  cl.w = cl.w.filter(function (x) { return String(x || '').trim() && String(x).trim().toLowerCase() !== ans; });
  if (cl.w.length < 2) H.ensure(cl);
  return cl;
}

d.boards.forEach(function (b) {
  b.cats.forEach(function (c) { c.clues.forEach(fill); });
});
d.alts.forEach(function (bc) {
  bc.forEach(function (cc) { cc.forEach(function (row) { row.forEach(fill); }); });
});
d.bank.forEach(function (c) {
  if (c) {
    if (c._touched || !c.h || !c.w || c.w.length < 2) fill(c);
    delete c._touched; delete c._force_diff; delete c._flipped;
  }
  else if (c && (!c.h || !c.w || c.w.length < 2)) fill(c);
});

function q(s) { return JSON.stringify(s == null ? '' : s); }
function serClue(c) {
  return '    [' + [c.q, c.a, c.h || ''].concat(c.w || []).map(q).join(',') + ']';
}
function serCat(cat) {
  return '  C(' + q(cat.name) + ',[\n' + cat.clues.map(serClue).join(',\n') + '\n  ])';
}
function serDefault(boards) {
  return 'var DEFAULT={boards:[\n' + boards.map(function (b) {
    return ' {name:' + q(b.name) + ',cats:[\n' + b.cats.map(serCat).join(',\n') + '\n ]}';
  }).join(',\n') + '\n]};\n';
}
function serAlts(alts) {
  // Keep compact JSON; functionally identical to the original object literal.
  return 'var ALTS=' + JSON.stringify(alts) + ';\n';
}

const block = serDefault(d.boards) + serAlts(d.alts);

function patchHtml(path) {
  const s = fs.readFileSync(path, 'utf8');
  const start = s.indexOf('var DEFAULT={boards:[');
  const end = s.indexOf('ALTS.forEach');
  if (start < 0 || end < 0) throw new Error('markers missing in ' + path);
  const out = s.slice(0, start) + block + s.slice(end);
  if (out.indexOf('ALTS.forEach') < 0) throw new Error('lost ALTS.forEach in ' + path);
  fs.writeFileSync(path, out);
  return { before: s.length, after: out.length };
}

const t = patchHtml(ROOT + '/teacher.html');
const st = patchHtml(ROOT + '/student.html');
fs.writeFileSync(ROOT + '/bank.js',
  'window.IGQ_COURSES=' + JSON.stringify(d.courses) + ';\n' +
  'window.IGQ_BANK=' + JSON.stringify(d.bank) + ';\n'
);
console.log(JSON.stringify({ teacher: t, student: st, bank: d.bank.length }));

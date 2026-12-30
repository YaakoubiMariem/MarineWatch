const fs = require('fs');

const [source, target] = process.argv.slice(2);
if (!source || !target) throw new Error('usage: render_academic_report.js source.md target.html');
const escapeHtml = value => value.replace(/[‐‑‒–—]/g, '-').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
function inline(value) {
  let html = escapeHtml(value);
  html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
  html = html.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  html = html.replace(/\*([^*]+)\*/g, '<em>$1</em>');
  html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2">$1</a>');
  return html;
}
const lines = fs.readFileSync(source, 'utf8').replace(/^\uFEFF/, '').split(/\r?\n/);
const out = [];
let inCode = false, code = [], list = null;
const closeList = () => { if (list) { out.push(`</${list}>`); list = null; } };
for (let i=0; i<lines.length; i++) {
  const line = lines[i];
  if (line.startsWith('```')) {
    closeList();
    if (inCode) { out.push(`<pre><code>${code.map(escapeHtml).join('\n')}</code></pre>`); code=[]; inCode=false; }
    else inCode=true;
    continue;
  }
  if (inCode) { code.push(line); continue; }
  if (line.startsWith('|')) {
    closeList();
    const rows=[];
    while(i<lines.length && lines[i].startsWith('|')) {
      const cells=lines[i++].trim().replace(/^\||\|$/g,'').split('|').map(x=>x.trim());
      if (!cells.every(x=>/^:?-{3,}:?$/.test(x.replace(/\s/g,'')))) rows.push(cells);
    }
    i--;
    if(rows.length) {
      out.push('<table><thead><tr>'+rows[0].map(x=>`<th>${inline(x)}</th>`).join('')+'</tr></thead><tbody>'+rows.slice(1).map(r=>'<tr>'+r.map(x=>`<td>${inline(x)}</td>`).join('')+'</tr>').join('')+'</tbody></table>');
    }
    continue;
  }
  if (!line.trim() || line.trim()==='---') { closeList(); continue; }
  const heading=line.match(/^(#{1,3})\s+(.*)$/);
  if(heading){ closeList(); const level=heading[1].length; out.push(`<h${level}>${inline(heading[2])}</h${level}>`); continue; }
  const bullet=line.match(/^[-*]\s+(.*)$/);
  const number=line.match(/^\d+\.\s+(.*)$/);
  if(bullet || number) {
    const kind=bullet?'ul':'ol';
    if(list!==kind){ closeList(); out.push(`<${kind}>`); list=kind; }
    out.push(`<li>${inline((bullet||number)[1])}</li>`); continue;
  }
  closeList(); out.push(`<p>${inline(line)}</p>`);
}
closeList();
if(inCode) out.push(`<pre><code>${code.map(escapeHtml).join('\n')}</code></pre>`);
const html=`<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>MarineWatch — Rapport académique</title><style>
@page { size: A4; margin: 16mm 17mm 18mm; }
* { box-sizing: border-box; } body { font: 9.6pt/1.42 Arial, sans-serif; color:#25313a; }
h1 { font-size:22pt; line-height:1.15; color:#103d4a; border-bottom:2px solid #126b78; padding-bottom:7px; margin:0 0 14px; }
h2 { font-size:14pt; color:#126b78; margin:18px 0 7px; break-after:avoid; }
h3 { font-size:11pt; color:#126b78; margin:12px 0 5px; break-after:avoid; }
p { margin:0 0 7px; } a { color:#126b78; text-decoration:none; overflow-wrap:anywhere; }
code { font:8pt Consolas,monospace; background:#eef3f4; padding:1px 3px; }
pre { white-space:pre-wrap; overflow-wrap:anywhere; background:#eef3f4; border-left:3px solid #126b78; padding:8px; font:8pt/1.35 Consolas,monospace; }
table { width:100%; border-collapse:collapse; margin:8px 0 12px; font-size:7.5pt; table-layout:fixed; }
th { background:#126b78; color:white; text-align:left; } th,td { border:0.5px solid #aab9bd; padding:5px; vertical-align:top; overflow-wrap:anywhere; }
tbody tr:nth-child(even) { background:#f2f6f7; } ul,ol { margin:0 0 9px; padding-left:20px; } li { margin:0 0 4px; }
</style></head><body>${out.join('\n')}</body></html>`;
fs.writeFileSync(target, html, 'utf8');
console.log(`HTML written: ${target}`);

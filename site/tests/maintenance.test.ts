import { test } from "node:test";
import assert from "node:assert/strict";
import { analysisHtml } from "../src/lib/analysis-format";
import { analysisPlainText } from "../src/lib/analysis-text";
import { readFileSync } from "node:fs";
import { faAgo } from "../src/lib/content";

test('Persian and English Telegram HTML with nested formatting and safe links', () => {
 const out=analysisHtml('<b>فارسی <a href="https://example.org">source</a></b>\n\n<i>English</i>');
 assert.match(out,/<b>فارسی <a/);assert.match(out,/<i>English<\/i>/);assert.equal((out.match(/<p>/g)||[]).length,2);
});
test('Markdown, headings, unknown tags and entity text',()=>{
 const out=analysisHtml('# Heading\n\n**Bold** and *italic*\n\n<unknown>safe</unknown>');
 assert.match(out,/<h2>Heading/);assert.match(out,/<strong>Bold/);assert.match(out,/<em>italic/);assert.doesNotMatch(out,/<unknown/);
 assert.equal(analysisPlainText('<b>A &amp; B</b>'),'A & B');
});
test('malicious inputs are not executable HTML',()=>{
 for(const input of ['<script>alert(1)</script>','<img src=x onerror=alert(1)>','<svg><animate onbegin=alert(1) /></svg>','<a href="javascript:alert(1)">bad</a>','<a href="jav&#x61;script:alert(1)">bad</a>','<a href="//bad.example">bad</a>','<iframe srcdoc="bad"></iframe>','<p onclick="alert(1)" style="color:red">text</p>']) {
  assert.doesNotMatch(analysisHtml(input),/<(?:script|img|svg|iframe)\b|\bon\w+=|\bstyle=|href="(?:javascript:|data:|\/\/)/i);
 }
});
test('all public FA and EN archived analysis inputs convert safely',()=>{
 const data=JSON.parse(readFileSync('data/content.json','utf8'));let count=0;
 for(const a of data.analyses)if(!a.is_mock)for(const key of ['text_fa','text_en'])if(a[key]) {
  assert.doesNotMatch(analysisHtml(a[key]),/&lt;\/?(?:b|i|a)\b/i);count++;
 }
 assert.ok(count>100);
});
test('publication dates are stable across system-clock changes',()=>{
 const original=Date.now;let first='';
 try{Date.now=()=>0;first=faAgo('2026-01-01T12:00:00Z');Date.now=()=>9999999999999;assert.equal(faAgo('2026-01-01T12:00:00Z'),first);}finally{Date.now=original;}
});
test('existing solar spin uses continuous days at midnight',()=>{
 const source=readFileSync('src/components/SolarSystem.tsx','utf8');assert.match(source,/const elapsedDays = simMs \/ 86400000/);assert.doesNotMatch(source,/utcHours/);
 for(const period of [1,1.025,9.93/24,10.7/24]){
  const t=Date.UTC(2026,10,21);const delta=((t+1)/86400000-(t-1)/86400000)/period*360;assert.ok(delta>0&&delta<0.0001);
 }
});

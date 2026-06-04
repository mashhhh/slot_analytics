'use strict';

const $ = (s, r = document) => r.querySelector(s);
const pad2 = n => String(n).padStart(2, '0');
const fmt = n => (n == null ? '-' : n.toLocaleString('ja-JP'));
const signCls = n => (n > 0 ? 'plus' : n < 0 ? 'minus' : '');
const diffStr = n => (n == null ? '-' : (n > 0 ? '+' : '') + n.toLocaleString('ja-JP'));
const diffStr1 = n => (n == null ? '-' : (n > 0 ? '+' : '') + n.toLocaleString('ja-JP', { minimumFractionDigits: 1, maximumFractionDigits: 1 }));
const comp = v => (v == null ? '-' : '1/' + v);

async function getJSON(path) {
  const r = await fetch(path, { cache: 'no-cache' });
  if (!r.ok) throw new Error(path + ' ' + r.status);
  return r.json();
}

let META = null;

/* ---- 機種名 → 通称（部分一致で判定。具体的なものを先に置く） ---- */
const NICK_RULES = [
  ['転生の章', '北斗転生2'], ['スマスロ北斗', 'スマ北斗'],
  ['ネオアイムジャグラー', 'アイム'], ['マイジャグラー', 'マイジャグ'],
  ['ハッピージャグラー', 'ハッピー'], ['ファンキージャグラー', 'ファンキー'],
  ['ミスタージャグラー', 'ミスター'], ['ゴーゴージャグラー', 'ゴーゴー'],
  ['ウルトラミラクルジャグラー', 'ウルトラミラクル'], ['ジャグラーガールズ', 'ガールズ'],
  ['革命機ヴァルヴレイヴ2', 'ヴヴヴ2'], ['革命機ヴァルヴレイヴ', 'ヴヴヴ'],
  ['かぐや様', 'かぐや様'], ['からくりサーカス', 'からくり'],
  ['ゴッドイーター', 'ゴッドイーター'], ['東京リベンジャーズ', '東リベ'],
  ['東京喰種', '東京喰種'], ['ミリオンゴッド', '凱旋'],
  ['真打 吉宗', '真打吉宗'], ['吉宗', '吉宗'], ['化物語', '化物語'],
  ['新鬼武者', '鬼武者3'],
  ['海門', 'カバネリ海門'], ['カバネリ', 'カバネリ'],
  ['沖ドキ!DUO', '沖ドキDUO'], ['沖ドキ!GOLD', '沖ドキGOLD'],
  ['沖ドキ!BLACK', '沖ドキBLACK'], ['沖ドキ!ゴージャス', '沖ドキゴージャス'],
  ['ゴブリンスレイヤー', 'ゴブスレ2'], ['モンキーターン', 'モンキー'],
  ['いざ！番長', 'いざ番長'], ['番長ZERO', '番長ZERO'],
  ['クレアの秘宝伝', 'クレア秘宝伝'], ['秘宝伝', '秘宝伝'],
  ['炎炎ノ消防隊2', '炎炎2'], ['炎炎ノ消防隊', '炎炎'],
  ['鉄拳', '鉄拳6'], ['攻殻機動隊', '攻殻'], ['ヨルムンガンド', 'ヨルムン'],
  ['チバリヨ', 'チバリヨ2'], ['デビル メイ クライ', 'デビメイ5'],
  ['ニューキングハナハナ', 'キンハナ'], ['新ハナビ', '新ハナビ'], ['ハナビ', 'ハナビ'],
  ['防御力に極振り', '防振り'], ['主役は銭形5', '銭形5'], ['主役は銭形4', '銭形4'],
  ['ビッグドリーム', 'ビッグドリーム'], ['無職転生', '無職転生'],
  ['バイオハザード RE:3', 'バイオRE3'], ['バイオハザード5', 'バイオ5'],
  ['ガンダムユニコーン', 'ガンダムUC'], ['マギアレコード', 'マギレコ'],
  ['モンスターハンター', 'モンハンライズ'], ['七つの魔剣', '七つの魔剣'],
  ['スーパーブラックジャック', 'スーパーBJ'], ['ToLOVEる', 'ToLOVEる'],
  ['超電磁砲', '超電磁砲2'], ['スーパーリオエース', 'リオエース2'],
  ['戦国乙女', '戦国乙女4'], ['アズールレーン', 'アズレン'],
  ['レヴュースタァライト', 'レヴュスタ'], ['アレックス', 'アレックス'],
  ['不二子', '不二子BT'], ['プリズムナナ', 'プリズムナナ'], ['バーサス', 'バーサス'],
  ['サンダーV', 'サンダーV'], ['銀河英雄伝説', '銀英伝'], ['ネオプラネット', 'ネオプラネット'],
  ['クランキー', 'クランキー'], ['範馬刃牙', '刃牙'], ['ハーレムエース', 'ハーレムエース'],
  ['ヱヴァンゲリヲン', 'エヴァ約束の扉'], ['麻雀物語', '麻雀物語'], ['Sister Quest', 'シスタクエ'],
  ['ソードアート', 'SAO'], ['真・一騎当千', '一騎当千'], ['ゴジラ対エヴァ', 'ゴジエヴァ'],
  ['シャーマンキング', 'シャーマンキング'], ['バーニングエクスプレス', 'バーニング'],
  ['ラブ嬢', 'ラブ嬢3'], ['転生したら剣でした', '転生剣'], ['絶対衝激', '絶対衝激4'],
  ['緑ドン', '緑ドン'], ['わたしの幸せな結婚', 'わた婚'], ['アクダマドライブ', 'アクダマ'],
  ['虚構推理', '虚構推理'], ['ミリオンライブ', 'アイマス'], ['うみねこ', 'うみねこ2'],
  ['タクトオーパス', 'タクトオーパス'], ['異世界かるてっと', '異かる'], ['頭文字D', '頭文字D'],
];
function nick(name) {
  if (!name) return '';
  for (const [needle, n] of NICK_RULES) if (name.includes(needle)) return n;
  return name
    .replace(/^(Lスマスロ|スマスロ|スマート沖スロ|パチスロ|A‐SLOT\+|L)\s*/, '')
    .split(/[\s　]/)[0].slice(0, 8);
}

/* ---- タブ切替（URLハッシュで履歴管理＝ブラウザの戻るで一覧へ戻れる） ---- */
let dailyScroll = 0;
const curTab = () => (document.querySelector('.tab.active')?.id.replace('tab-', '') || 'daily');

function activateTab(t) {
  document.querySelectorAll('.tabs button').forEach(x => x.classList.toggle('active', x.dataset.tab === t));
  document.querySelectorAll('.tab').forEach(x => x.classList.toggle('active', x.id === 'tab-' + t));
}

function route() {
  const [tabRaw, param] = location.hash.replace(/^#/, '').split('=');
  const t = (tabRaw === 'dai' || tabRaw === 'machine') ? tabRaw : 'daily';
  const prev = curTab();
  if (prev === 'daily' && t !== 'daily') dailyScroll = window.scrollY;  // 一覧の位置を保存
  activateTab(t);
  if (t === 'dai' && param && $('#daiSelect').value !== param) {
    $('#daiSelect').value = param;
    loadDai();
  }
  window.scrollTo(0, t === 'daily' ? dailyScroll : 0);                  // 戻ったら一覧の位置を復元
}
window.addEventListener('hashchange', route);

document.querySelectorAll('.tabs button').forEach(b => {
  b.addEventListener('click', () => {
    const t = b.dataset.tab;
    location.hash = (t === 'dai') ? ('dai=' + ($('#daiSelect').value || META.dai[0])) : t;
  });
});

/* ====== 日別 ====== */
let dailyRows = [];
let dailySort = { k: 'dai', asc: true };   // 既定は台番号順
let dailyIdx = 0;
let dailyChip = null;                       // 選択中の機種(通称)。null=すべて / '__other__'=その他
let dailyMajor = new Set();                  // メジャー機種(11台以上)の通称集合
const WD = '日月火水木金土';

function renderDailyCards(rows) {
  const n = rows.length;
  const td = rows.reduce((s, r) => s + (r.diff || 0), 0);
  const wins = rows.reduce((s, r) => s + ((r.diff || 0) > 0 ? 1 : 0), 0);
  const avg = n ? td / n : 0;
  const wr = n ? wins / n * 100 : 0;
  const cards = [
    ['台数', fmt(n), null],
    ['総差枚', diffStr(td), td],
    ['平均差枚', diffStr1(avg), avg],
    ['勝率', `${wr.toFixed(1)}%<span class="frac">${fmt(wins)}/${fmt(n)}台</span>`, null],
  ];
  $('#dailySummary').innerHTML = cards.map(([l, v, cv]) =>
    `<div class="card"><div class="label">${l}</div><div class="val ${cv == null ? '' : signCls(cv)}">${v}</div></div>`).join('');
}

function buildDailyChips() {
  const counts = {};
  for (const r of dailyRows) { const k = nick(r.name); counts[k] = (counts[k] || 0) + 1; }
  const major = Object.entries(counts)
    .filter(([, c]) => c > 10)                              // 11台以上＝メジャー
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  dailyMajor = new Set(major.map(([k]) => k));
  const otherCount = dailyRows.filter(r => !dailyMajor.has(nick(r.name))).length;

  // 選択が当日存在しなければ解除
  if (dailyChip === '__other__') { if (otherCount === 0) dailyChip = null; }
  else if (dailyChip && !dailyMajor.has(dailyChip)) dailyChip = null;

  const chip = (label, val, count) =>
    `<button class="chip${dailyChip === val ? ' active' : ''}" data-v="${val == null ? '' : val}">${label}<span class="c">${count}</span></button>`;
  let html = chip('すべて', null, dailyRows.length) +
    major.map(([k, c]) => chip(k, k, c)).join('');
  if (otherCount > 0) html += chip('その他', '__other__', otherCount);
  $('#dailyChips').innerHTML = html;
}

function setDailyIdx(i) {
  dailyIdx = Math.max(0, Math.min(META.dates.length - 1, i));
  $('#dailyDate').value = META.dates[dailyIdx];
  $('#dailyPrev').disabled = dailyIdx === 0;
  $('#dailyNext').disabled = dailyIdx === META.dates.length - 1;
  loadDaily();
}

async function initDaily() {
  const inp = $('#dailyDate');
  inp.min = META.dates[0];
  inp.max = META.dates[META.dates.length - 1];
  inp.addEventListener('change', () => {
    const v = inp.value;
    let i = META.dates.indexOf(v);
    if (i < 0) {                              // 欠損日を選んだら直近の存在日へ
      i = META.dates.findIndex(d => d >= v);
      if (i < 0) i = META.dates.length - 1;
    }
    setDailyIdx(i);
  });
  $('#dailyPrev').addEventListener('click', () => setDailyIdx(dailyIdx - 1));
  $('#dailyNext').addEventListener('click', () => setDailyIdx(dailyIdx + 1));
  $('#dailyFilter').addEventListener('input', renderDaily);
  $('#dailyChips').addEventListener('click', e => {
    const b = e.target.closest('.chip'); if (!b) return;
    dailyChip = b.dataset.v || null;
    buildDailyChips();
    renderDaily();
  });
  $('#dailyTable thead').addEventListener('click', e => {
    const k = e.target.dataset.k; if (!k) return;
    dailySort = { k, asc: dailySort.k === k ? !dailySort.asc : (k === 'dai') };
    renderDaily();
  });
  setDailyIdx(META.dates.length - 1);        // 既定は最新日
}

async function loadDaily() {
  const date = $('#dailyDate').value;
  const [y, m, d] = date.split('-').map(Number);
  const wdi = new Date(y, m - 1, d).getDay();
  const wdEl = $('#dailyWd');
  wdEl.textContent = '(' + WD[wdi] + ')';
  wdEl.className = 'wd' + (wdi === 6 ? ' sat' : wdi === 0 ? ' sun' : '');
  const data = await getJSON(`data/daily/${date}.json`);
  dailyRows = data.rows;
  buildDailyChips();
  renderDaily();
}

function renderDaily() {
  const q = $('#dailyFilter').value.trim().toLowerCase();
  let rows = dailyRows.filter(r => {
    if (dailyChip === '__other__') { if (dailyMajor.has(nick(r.name))) return false; }
    else if (dailyChip) { if (nick(r.name) !== dailyChip) return false; }
    return !q || r.name.toLowerCase().includes(q) || nick(r.name).toLowerCase().includes(q) || String(r.dai).includes(q);
  });
  renderDailyCards(rows);   // カードは絞り込み後の表示台で計算
  const { k, asc } = dailySort;
  rows.sort((a, b) => {
    let x = a[k], y = b[k];
    if (k === 'name') return asc ? x.localeCompare(y) : y.localeCompare(x);
    x = x == null ? -Infinity : x; y = y == null ? -Infinity : y;
    return asc ? x - y : y - x;
  });
  $('#dailyTable tbody').innerHTML = rows.map(r => `<tr>
    <td><a href="#" data-dai="${r.dai}">${r.dai}</a></td>
    <td title="${r.name}">${nick(r.name)}</td><td>${fmt(r.g)}</td>
    <td class="${signCls(r.diff)}">${diffStr(r.diff)}</td>
    <td>${fmt(r.bb)}</td><td>${fmt(r.rb)}</td><td>${comp(r.comp)}</td>
  </tr>`).join('');
  $('#dailyTable tbody').querySelectorAll('a[data-dai]').forEach(a =>
    a.addEventListener('click', e => {
      e.preventDefault();
      location.hash = 'dai=' + a.dataset.dai;   // 履歴に積む→戻るで一覧へ
    }));
}

/* ====== 台別推移 ====== */
let daiChart = null;
let daiSeries = [];

const mdw = date => {
  const [y, m, d] = date.split('-').map(Number);
  return `${m}/${d}(${WD[new Date(y, m - 1, d).getDay()]})`;
};
// 表用：MM/DD(曜) で土=青・日=赤に色分け
const dateLabel = date => {
  const [y, m, d] = date.split('-').map(Number);
  const w = new Date(y, m - 1, d).getDay();
  const cls = w === 6 ? ' class="minus"' : w === 0 ? ' class="plus"' : '';
  return `${pad2(m)}/${pad2(d)}<span${cls}>(${WD[w]})</span>`;
};

async function initDai() {
  const sel = $('#daiSelect');
  sel.innerHTML = META.dai.map(d => `<option value="${d}">${d}</option>`).join('');
  sel.addEventListener('change', () => {
    history.replaceState(null, '', '#dai=' + sel.value);   // URL同期(履歴は増やさない)
    loadDai();
  });
  $('#daiDay').insertAdjacentHTML('beforeend',
    Array.from({ length: 31 }, (_, i) => `<option value="${i + 1}">${i + 1}日</option>`).join(''));
  $('#daiPeriod').addEventListener('change', renderDai);
  $('#daiWd').addEventListener('change', renderDai);
  $('#daiDigit').addEventListener('change', renderDai);
  $('#daiDay').addEventListener('change', renderDai);
  await loadDai();
}

async function loadDai() {
  const dai = $('#daiSelect').value || META.dai[0];
  const data = await getJSON(`data/dai/${dai}.json`);
  daiSeries = data.series;
  const names = [...new Set(daiSeries.map(r => r.name))];
  const dn = $('#daiName');
  dn.textContent = [...new Set(names.map(nick))].join(' / ');
  dn.title = names.join(' / ');
  renderDai();
}

function renderDai() {
  // 条件フィルタ（曜日・特定日）→ 期間で直近N件
  const wd = $('#daiWd').value, dg = $('#daiDigit').value, dom = $('#daiDay').value;
  const filtered = daiSeries.filter(r => {
    const [y, m, d] = r.date.split('-').map(Number);
    const day = new Date(y, m - 1, d).getDay();
    if (wd === 'we' && !(day === 0 || day === 6)) return false;
    if (wd === 'wd' && (day === 0 || day === 6)) return false;
    if (dg && !String(d).includes(dg)) return false;
    if (dom && d !== Number(dom)) return false;
    return true;
  });
  const n = parseInt($('#daiPeriod').value, 10) || 10;
  const recent = filtered.slice(-n);
  const many = recent.length > 16;          // 日数が多い時は間引き＆1段表示
  const labels = recent.map(r => {
    const [y, m, d] = r.date.split('-').map(Number);
    const wd = WD[new Date(y, m - 1, d).getDay()];
    return many ? `${m}/${d}` : [`${m}/${d}`, `(${wd})`];   // 配列＝2段表示
  });
  const vals = recent.map(r => r.diff || 0);
  const colors = vals.map(v => (v >= 0 ? '#e02828' : '#1668d8'));

  if (daiChart) daiChart.destroy();
  daiChart = new Chart($('#daiChart'), {
    type: 'bar',
    data: { labels, datasets: [{ label: '差枚', data: vals, backgroundColor: colors, borderRadius: 3, maxBarThickness: 46 }] },
    options: {
      maintainAspectRatio: false,
      scales: {
        x: {
          ticks: { color: '#3a4250', font: { size: 11 }, maxRotation: 0, autoSkip: many, maxTicksLimit: many ? 12 : 100 },
          grid: { display: false },
        },
        y: { ticks: { color: '#6b7484' }, grid: { color: '#e2e6ec' }, border: { color: '#e2e6ec' } },
      },
      plugins: {
        legend: { display: false },
        tooltip: { callbacks: { title: items => mdw(recent[items[0].dataIndex].date), label: c => '差枚 ' + diffStr(c.parsed.y) } },
      },
    },
  });

  // 表もグラフと同じ条件・期間（新しい順）
  $('#daiTable tbody').innerHTML = recent.slice().reverse().map(r => `<tr>
    <td>${dateLabel(r.date)}</td><td title="${r.name}">${nick(r.name)}</td><td>${fmt(r.g)}</td>
    <td class="${signCls(r.diff)}">${diffStr(r.diff)}</td>
    <td>${fmt(r.bb)}</td><td>${fmt(r.rb)}</td><td>${comp(r.comp)}</td>
  </tr>`).join('');
}

/* ====== 機種別 ====== */
let machineRows = [];
let machineSort = { k: 'total_diff', asc: false };

async function initMachine() {
  const data = await getJSON('data/machines.json');
  machineRows = data.machines;
  $('#machineFilter').addEventListener('input', renderMachine);
  $('#machineTable thead').addEventListener('click', e => {
    const k = e.target.dataset.k; if (!k) return;
    machineSort = { k, asc: machineSort.k === k ? !machineSort.asc : false };
    renderMachine();
  });
  renderMachine();
}

function renderMachine() {
  const q = $('#machineFilter').value.trim().toLowerCase();
  let rows = machineRows.filter(m => !q || m.name.toLowerCase().includes(q) || nick(m.name).toLowerCase().includes(q));
  const { k, asc } = machineSort;
  rows.sort((a, b) => {
    let x = a[k], y = b[k];
    if (k === 'name') return asc ? x.localeCompare(y) : y.localeCompare(x);
    return asc ? x - y : y - x;
  });
  $('#machineTable tbody').innerHTML = rows.map(m => `<tr>
    <td title="${m.name}">${nick(m.name)}</td>
    <td class="${signCls(m.avg_diff)}">${diffStr1(m.avg_diff)}</td>
    <td>${m.win_rate}</td><td>${m.days}</td>
    <td class="${signCls(m.total_diff)}">${diffStr(m.total_diff)}</td>
    <td>${fmt(m.total_games)}</td>
  </tr>`).join('');
}

/* ====== 起動 ====== */
(async () => {
  try {
    META = await getJSON('data/meta.json');
    $('#meta').innerHTML =
      `データ期間 ${META.dates[0]} 〜 ${META.dates[META.dates.length - 1]}` +
      `（${META.dates.length}日 / ${META.dai.length}台 / ${META.machine_count}機種）` +
      `<br>更新 ${META.generated_at.slice(0, 16).replace('T', ' ')}`;
    await initDaily();
    await initDai();
    await initMachine();
    route();   // 起動時はURLハッシュに応じたタブを表示（#dai=891 等のリロードにも対応）
  } catch (e) {
    document.querySelector('main').innerHTML =
      `<p style="color:#ff6b6b">読み込みエラー: ${e.message}</p>`;
  }
})();

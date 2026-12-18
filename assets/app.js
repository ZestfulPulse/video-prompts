'use strict';
const PAGE = 48;
let PROMPTS = [], CREATORS = [], META = {};
let shown = PAGE, favOnly = false;
const favs = new Set(JSON.parse(localStorage.getItem('vp-favs') || '[]'));
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

function facetOptions(sel, values, label) {
  const counts = new Map();
  for (const p of PROMPTS) for (const v of values(p)) if (v) counts.set(v, (counts.get(v) || 0) + 1);
  const opts = [...counts.entries()].sort((a, b) => b[1] - a[1]);
  sel.innerHTML = `<option value="">${label} 전체</option>` +
    opts.map(([v, n]) => `<option value="${esc(v)}">${esc(v)} (${n})</option>`).join('');
}

function filtered() {
  const q = $('q').value.trim().toLowerCase();
  const model = $('f-model').value, cat = $('f-category').value, cam = $('f-camera').value;
  let list = PROMPTS.filter(p =>
    (!model || p.model === model) &&
    (!cat || p.category === cat) &&
    (!cam || (p.camera || []).includes(cam)) &&
    (!favOnly || favs.has(p.sourceUrl)) &&
    (!q || [p.title, p.summaryKo, p.description, p.creatorName, p.creatorHandle, p.model, p.category]
      .join(' ').toLowerCase().includes(q)));
  const sort = $('sort').value;
  list = [...list].sort((a, b) =>
    sort === 'oldest' ? String(a.publishedDate).localeCompare(String(b.publishedDate)) :
    sort === 'title' ? String(a.title).localeCompare(String(b.title)) :
    sort === 'duration' ? (b.durationSec || 0) - (a.durationSec || 0) :
    String(b.publishedDate).localeCompare(String(a.publishedDate)));
  return list;
}

function card(p) {
  const fav = favs.has(p.sourceUrl);
  const spec = [p.model, p.category, ...(p.camera || []), p.lighting, p.aspectRatio,
    p.durationSec ? p.durationSec + '초' : '', p.publishedDate].filter(Boolean).join(' · ');
  return `<article class="card">
    <a class="thumb" href="${esc(p.sourceUrl)}" target="_blank" rel="noopener">
      ${p.thumb ? `<img src="${esc(p.thumb)}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.remove()">` : ''}
      <span class="badge">${esc(p.model)}</span>
    </a>
    <button class="fav${fav ? ' on' : ''}" data-fav="${esc(p.sourceUrl)}" title="즐겨찾기" aria-label="즐겨찾기">${fav ? '★' : '☆'}</button>
    <div class="body">
      <h3><a href="${esc(p.sourceUrl)}" target="_blank" rel="noopener">${esc(p.title)}</a></h3>
      ${p.summaryKo ? `<p class="summary"><span class="tag">한국어 요약 · 자동 요약</span><br>${esc(p.summaryKo)}</p>` : ''}
      <p class="meta">${esc(spec)}</p>
      <p class="meta">${esc(p.creatorName || '')}${p.creatorHandle ? ' @' + esc(p.creatorHandle) : ''}</p>
      <div class="links">
        <a href="${esc(p.sourceUrl)}" target="_blank" rel="noopener">프롬프트 전문 (vflow) ↗</a>
        ${p.xUrl ? `<a href="${esc(p.xUrl)}" target="_blank" rel="noopener">X 원본 ↗</a>` : ''}
      </div>
    </div>
  </article>`;
}

function render() {
  const list = filtered();
  $('count').textContent = `${list.length.toLocaleString()}개 중 1–${Math.min(shown, list.length)} 표시`;
  $('grid').innerHTML = list.slice(0, shown).map(card).join('') ||
    '<p class="count">조건에 맞는 프롬프트가 없어요.</p>';
  $('more').style.display = shown < list.length ? '' : 'none';
  document.querySelectorAll('[data-fav]').forEach(btn => btn.onclick = () => {
    const url = btn.dataset.fav;
    favs.has(url) ? favs.delete(url) : favs.add(url);
    localStorage.setItem('vp-favs', JSON.stringify([...favs]));
    render();
  });
}

function renderCreators() {
  $('creators').innerHTML = CREATORS.map(c => `<div class="creator">
    <div class="rank">#${c.rank}</div>
    <div>
      <h3><a href="https://vflow.live/creators/${esc(c.handle)}/" target="_blank" rel="noopener">${esc(c.name)}</a></h3>
      <p>@${esc(c.displayHandle || c.handle)} · 프롬프트 ${Number(c.promptCount).toLocaleString()}개</p>
      <p>${esc((c.models || []).join(' · '))}</p>
    </div>
  </div>`).join('');
}

async function init() {
  const [p, c] = await Promise.all([
    fetch('data/prompts.json').then(r => r.json()),
    fetch('data/creators.json').then(r => r.json()),
  ]);
  PROMPTS = p.prompts; META = p.meta; CREATORS = c;
  $('stats').innerHTML = [
    [META.indexed.toLocaleString() + '개', `색인된 프롬프트 (전체 ${META.totalOnVflow.toLocaleString()}개 중)`],
    [META.summarized.toLocaleString() + '개', '한국어 요약'],
    [META.creatorsIndexed + '명', `크리에이터 TOP (전체 ${META.totalCreators}명 중)`],
    [new Set(PROMPTS.map(x => x.model)).size + '종', '모델'],
  ].map(([b, s]) => `<div class="stat"><b>${b}</b><span>${s}</span></div>`).join('');
  $('asof').textContent = META.asOf || '';
  facetOptions($('f-model'), p => [p.model], '모델');
  facetOptions($('f-category'), p => [p.category], '카테고리');
  facetOptions($('f-camera'), p => p.camera || [], '카메라');
  render(); renderCreators();
}

for (const id of ['q', 'f-model', 'f-category', 'f-camera', 'sort'])
  $(id).addEventListener('input', () => { shown = PAGE; render(); });
$('more').onclick = () => { shown += PAGE; render(); };
$('fav-only').onclick = e => {
  favOnly = !favOnly;
  e.currentTarget.classList.toggle('on', favOnly);
  e.currentTarget.setAttribute('aria-pressed', favOnly);
  shown = PAGE; render();
};
$('tab-prompts').onclick = () => {
  $('view-prompts').hidden = false; $('view-creators').hidden = true;
  $('tab-prompts').classList.add('on'); $('tab-creators').classList.remove('on');
};
$('tab-creators').onclick = () => {
  $('view-prompts').hidden = true; $('view-creators').hidden = false;
  $('tab-creators').classList.add('on'); $('tab-prompts').classList.remove('on');
};
init().catch(e => { $('count').textContent = '데이터를 불러오지 못했어요: ' + e.message; });

/* =====================================================================
   お知らせ・イベントの共通部品（TOP・お知らせ・活動スケジュールで使う）
   ---------------------------------------------------------------------
   ・中身は vov_assets/vov-data.js（microCMS から自動で入る）の info と events
   ・カードは写真を押しても文字を押しても、同じ記事ページ（vov_news.html#id）を開く。
     記事ページにチラシ全体と本文が並ぶ
   ・並び順：この1週間に出したお知らせ（新しい順。中止の連絡など）→ これからのもの（日付の近い順）
     → 前のお知らせ（新しい順）。終わったイベントは TOP には出さず、お知らせのページの最後に残す
   ===================================================================== */
window.VOV_INFO = (function () {
  'use strict';
  var D = window.VOV_DATA || {}, W = ['日', '月', '火', '水', '木', '金', '土'];
  var esc = function (t) { return String(t == null ? '' : t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var day = function (s) { return new Date(s + 'T00:00:00'); };
  var p2 = function (n) { return String(n).padStart(2, '0'); };
  var ymd = function (s) { var d = day(s); return d.getFullYear() + '.' + p2(d.getMonth() + 1) + '.' + p2(d.getDate()) + '（' + W[d.getDay()] + '）'; };
  var md = function (s) { var d = day(s); return (d.getMonth() + 1) + '/' + d.getDate(); };
  var today = new Date(); today.setHours(0, 0, 0, 0);
  var weekAgo = new Date(today); weekAgo.setDate(weekAgo.getDate() - 7);
  var asc = function (a, b) { return a.date < b.date ? -1 : a.date > b.date ? 1 : 0; }, desc = function (a, b) { return asc(b, a); };

  var all = (D.info || []).map(function (x) { return Object.assign({ kind: 'notice' }, x); })
    .concat((D.events || []).map(function (x) { return Object.assign({ kind: 'event' }, x); }))
    .filter(function (x) { return x.date; });
  var isFresh = function (x) { var d = day(x.date); return x.kind === 'notice' && d <= today && d >= weekAgo; };
  var fresh = all.filter(isFresh).sort(desc);
  var upcoming = all.filter(function (x) { return !isFresh(x) && day(x.date) >= today; }).sort(asc);
  var older = all.filter(function (x) { return !isFresh(x) && day(x.date) < today; }).sort(desc);
  var now = fresh.concat(upcoming);

  function href(it) { return 'vov_news.html#' + encodeURIComponent(it.id || ''); }
  function tagOf(it) { return it.tag || (it.kind === 'notice' ? 'お知らせ' : 'イベント'); }
  function meta(it) {
    return '<div class="info-meta"><span class="info-tag' + (it.kind === 'notice' ? ' notice' : '') + '">' + esc(tagOf(it)) + '</span><span class="info-date">' + ymd(it.date) + '</span></div>';
  }
  function card(it) {
    var d = day(it.date);
    var ph = it.image
      ? '<div class="info-ph has-img"><img src="' + esc(it.image) + '" alt="' + esc(it.title) + '" loading="lazy" decoding="async"></div>'
      : '<div class="info-ph" aria-hidden="true"><span class="d">' + md(it.date) + '</span><span class="w">' + W[d.getDay()] + '</span></div>';
    var when = [it.time, it.place].filter(Boolean).join('　');
    return '<a class="info-card' + (it.image ? ' has-img' : '') + '" href="' + esc(href(it)) + '">' + ph
      + '<div class="info-body">' + meta(it) + '<h3 class="info-title">' + esc(it.title) + '</h3>'
      + (when ? '<p class="info-when">' + esc(when) + '</p>' : '')
      + (it.text ? '<p class="info-text">' + esc(it.text) + '</p>' : '')
      + '<span class="info-more">くわしく見る →</span></div></a>';
  }
  /* 本文：空行で段落、改行はそのまま、URL はリンクに */
  function paras(t) {
    return String(t || '').split(/\n\s*\n/).filter(function (p) { return p.trim(); }).map(function (p) {
      return '<p>' + esc(p.trim()).replace(/https?:\/\/[A-Za-z0-9\-._~:\/?#\[\]@!$'()*+,;=%&]+/g, function (u) {
        return '<a href="' + u + '" target="_blank" rel="noopener">' + u + '</a>';
      }).replace(/\n/g, '<br>') + '</p>';
    }).join('');
  }
  return { esc: esc, day: day, ymd: ymd, md: md, all: all, top: now.concat(older.filter(function (x) { return x.kind === 'notice'; })), list: now.concat(older), href: href, meta: meta, card: card, paras: paras };
})();

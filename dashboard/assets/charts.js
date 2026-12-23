"use strict";
function renderMetrics(target, rows) {
  const palette = {
    insertion:["Insertion","#d1495b"], merge:["Merge","#00798c"],
    quick_last:["Quick · last","#e0a100"], quick_mo3:["Quick · Mo3","#30638e"],
    heap:["Heap","#794c9e"], timsort:["Timsort","#238543"]
  };
  const label = row => palette[row.algorithm]?.[0] || row.algorithm;
  function add(parent, tag, text) {
    const el = document.createElement(tag);
    el.textContent = text;
    parent.append(el);
    return el;
  }
  target.replaceChildren();
  for (const [key, title, unit, best] of [
    ["median_ms","Thời gian trung vị","ms","Nhanh nhất"],
    ["peak_kb","Bộ nhớ đỉnh","KiB","Ít bộ nhớ nhất"]
  ]) {
    const card = add(target,"section","");
    const valid = r => r.status === "ok" && String(r[key] ?? "").trim() !== "" &&
      Number.isFinite(+r[key]) && +r[key] >= 0;
    const score = r => valid(r) ? +r[key] : Infinity;
    const sorted = [...rows].sort((a,b) => score(a)-score(b));
    const max = Math.max(0,...sorted.filter(valid).map(score));
    add(card,"h3",title + " (" + unit + ")");
    const winners = sorted.filter(r => valid(r) && score(r) === score(sorted[0]));
    add(card,"p",winners.length ? best + " · " + winners.map(label).join(", ") : "Chưa có số liệu");
    for (const row of sorted) {
      const line = add(card,"div","");
      line.dataset.algorithm = row.algorithm;
      add(line,"span",label(row));
      const bar = add(add(line,"i",""),"b","");
      bar.style.backgroundColor = palette[row.algorithm]?.[1] || "#657986";
      bar.style.width = (valid(row) && max ? score(row)*100/max : 0) + "%";
      add(line,"strong",valid(row) ? score(row).toLocaleString("vi-VN",{maximumSignificantDigits:5}) : "—");
    }
  }
}
const latest = document.querySelector("#latestMetrics");
if (latest) renderMetrics(latest, JSON.parse(latest.dataset.rows));

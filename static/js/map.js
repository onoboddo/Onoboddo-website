(function () {
  'use strict';
  var el = document.getElementById('map');
  var data = document.getElementById('pins');
  if (!el || !data || !window.L) return;
  var pins = JSON.parse(data.textContent);
  var map = L.map(el, { scrollWheelZoom: false }).setView([23.7, 90.4], 7);
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 18,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  }).addTo(map);
  var bounds = [];
  pins.forEach(function (p) {
    var link = document.createElement('a');
    link.href = p.url;
    link.textContent = p.title;
    var box = document.createElement('div');
    box.appendChild(link);
    if (p.district) { box.appendChild(document.createElement('br')); box.appendChild(document.createTextNode(p.district)); }
    L.circleMarker([p.lat, p.lng], { radius: 9, color: '#124734', fillColor: '#e0a11b', fillOpacity: 0.9, weight: 2 }).addTo(map).bindPopup(box);
    bounds.push([p.lat, p.lng]);
  });
  if (bounds.length > 1) map.fitBounds(bounds, { padding: [30, 30] });
})();

import {esc, icon} from './ui.js';

const templates = {
  baseline: [
    [29, 0, 28, 4.1], [30, 2, 28, 4.2], [29, 0, 29, 4.0],
    [30, 1, 28, 4.2], [29, 0, 29, 4.1], [30, 1, 28, 4.2]
  ],
  rain: [
    [27, 0, 30, 3.9], [27, 1, 30, 4.0], [29, 5, 29, 4.3],
    [33, 16, 27, 5.8], [38, 24, 26, 8.2], [41, 19, 26, 10.1]
  ],
  dry: [
    [31, 1, 28, 4.3], [29, 0, 29, 4.1], [26, 0, 30, 4.2],
    [23, 0, 32, 4.0], [20, 0, 34, 4.1], [18, 0, 35, 4.2]
  ]
};

function buildScenarios([moistureOffset, rainFactor, temperatureOffset, turbidityOffset]) {
  return Object.fromEntries(Object.entries(templates).map(([name, days]) => [
    name, days.map(([moisture, rain, temperature, turbidity], i) => ({
      day: i + 1,
      moisture: moisture + moistureOffset,
      rain: Math.round(rain * rainFactor),
      temperature: temperature + temperatureOffset,
      turbidity: Number((turbidity + turbidityOffset).toFixed(1))
    }))
  ]));
}

// Fictional six-day sequences. Village names are labels for the demo and do not identify sensor sites.
export const villageReadings = [
  {village: 'Songaon', simulated: true, scenarios: buildScenarios([0, 1, 0, 0])},
  {village: 'Khed', simulated: true, scenarios: buildScenarios([3, 0.8, -1, -0.3])},
  {village: 'Pimpalgaon', simulated: true, scenarios: buildScenarios([-2, 1.1, 1, 0.5])}
];

const scenarioNames = {baseline: 'Baseline', rain: 'Heavy rain', dry: 'Dry spell'};
const metrics = [
  {field: 'moisture', title: 'Soil moisture', unit: '%', decimals: 0},
  {field: 'rain', title: 'Daily rain', unit: 'mm', decimals: 0},
  {field: 'temperature', title: 'Air temperature', unit: '°C', decimals: 0},
  {field: 'turbidity', title: 'Water turbidity', unit: 'NTU', decimals: 1}
];

function reviewSignal(days) {
  const first = days[0], last = days.at(-1);
  if (last.turbidity - first.turbidity >= 3 && last.rain > 0) {
    return {
      title: 'Check the water sampling point',
      detail: 'Turbidity rose after rainfall. Ask a helper to repeat the sample at the same point.',
      draft: 'बारिश के बाद नमूने में पानी का मटमैलापन बढ़ा है। कृपया उसी जगह से पानी का दूसरा नमूना लें और परिणाम ग्राम सहायक को बताएँ।'
    };
  }
  if (first.moisture - last.moisture >= 8 && days.slice(-3).every(day => day.rain === 0)) {
    return {
      title: 'Check soil moisture in the field',
      detail: 'Soil moisture fell across the six days. Ask a helper to check a second field before issuing irrigation guidance.',
      draft: 'नमूने में मिट्टी की नमी कम हुई है। कृपया पास के दूसरे खेत में भी नमी जाँचकर ग्राम सहायक को बताएँ।'
    };
  }
  return {
    title: 'Continue routine observations',
    detail: 'Moisture and turbidity stayed near their starting values in this sample.',
    draft: 'नमूने में मिट्टी की नमी और पानी का मटमैलापन लगभग एक जैसा रहा। अगली नियमित जाँच का परिणाम ग्राम सहायक को बताएँ।'
  };
}

function trendChart(days, metric) {
  const points = days.map(day => day[metric.field]);
  const top = Math.max(1, Math.ceil(Math.max(...points) * 1.1));
  const coords = points.map((value, i) => [36 + i * 80, 78 - value / top * 64]);
  const ticks = [0, top / 2, top].map(value => {
    const y = 78 - value / top * 64;
    return '<path class="vr-gridline" d="M36 '+y+'H436"/><text x="29" y="'+(y+3)+'" text-anchor="end">'+value+'</text>';
  }).join('');
  const line = coords.map(point => point.join(',')).join(' ');
  const markers = coords.map(([x,y],i) => '<circle cx="'+x+'" cy="'+y+'" r="3"><title>Day '+(i+1)+', '+points[i].toFixed(metric.decimals)+' '+metric.unit+'</title></circle>').join('');
  return '<svg class="vr-chart" role="img" aria-label="'+esc(metric.title)+' in '+esc(metric.unit)+' over six sample days" viewBox="0 0 448 100">'+ticks+
    '<polygon class="vr-fill" points="36,78 '+line+' 436,78"/><polyline class="vr-line" points="'+line+'"/>'+markers+
    '<text x="36" y="96">Day 1</text><text x="436" y="96" text-anchor="end">Day 6</text></svg>';
}

function dataTable(days) {
  return '<details class="vr-table"><summary>View six-day data</summary><div tabindex="0" role="region" aria-label="Six-day sample readings"><table><thead><tr><th scope="col">Day</th>'+
    metrics.map(m=>'<th scope="col">'+esc(m.title)+' ('+esc(m.unit)+')</th>').join('')+
    '</tr></thead><tbody>'+days.map(day=>'<tr><th scope="row">'+day.day+'</th>'+metrics.map(metric=>'<td>'+day[metric.field].toFixed(metric.decimals)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div></details>';
}

export function mountVillageReadings(root, {onDraft} = {}) {
  let selectedVillage = villageReadings[0], scenario = 'baseline', activeMetric = metrics[3];
  root.classList.add('workspace-card', 'card', 'village-readings');
  root.innerHTML = '<div class="card-heading"><span class="heading-icon">'+icon('signal',18)+'</span><h2>Village readings</h2><span class="subtle-chip">Synthetic data</span></div>'+
    '<div class="vr-controls"><label>Sample village<select name="sample-village">'+villageReadings.map((v,i)=>'<option value="'+i+'">'+esc(v.village)+'</option>').join('')+'</select></label>'+
    '<label>Scenario<select name="sample-scenario">'+Object.entries(scenarioNames).map(([key,name])=>'<option value="'+key+'">'+esc(name)+'</option>').join('')+'</select></label></div>'+
    '<div class="vr-metrics"></div><div class="vr-trend"><label>Six-day trend<select name="sample-metric">'+metrics.map(metric=>'<option value="'+metric.field+'"'+(metric===activeMetric?' selected':'')+'>'+esc(metric.title)+' ('+esc(metric.unit)+')</option>').join('')+'</select></label><div class="vr-chart-slot"></div></div><div class="vr-data-slot"></div>'+
    '<div class="vr-review"><p class="vr-signal-label">'+icon('info',15)+' Illustrative environmental review signal</p><h3></h3><p class="vr-detail"></p></div>'+
    (typeof onDraft==='function'?'<button type="button" class="outline vr-draft">'+icon('note',15)+'Draft village advisory</button>':'');
  function paint() {
    const days = selectedVillage.scenarios[scenario], latest = days.at(-1), signal = reviewSignal(days);
    root.querySelector('.vr-metrics').innerHTML = metrics.map(metric=>'<div><span>'+esc(metric.title)+'</span><strong>'+latest[metric.field].toFixed(metric.decimals)+' <small>'+esc(metric.unit)+'</small></strong></div>').join('');
    root.querySelector('.vr-chart-slot').innerHTML = trendChart(days, activeMetric);
    root.querySelector('.vr-data-slot').innerHTML = dataTable(days);
    root.querySelector('.vr-review h3').textContent = signal.title;
    root.querySelector('.vr-detail').textContent = signal.detail;
  }
  root.querySelector('[name="sample-village"]').onchange = event => {
    selectedVillage = villageReadings[Number(event.target.value)]; paint();
  };
  root.querySelector('[name="sample-scenario"]').onchange = event => {
    scenario = event.target.value; paint();
  };
  root.querySelector('[name="sample-metric"]').onchange = event => {
    activeMetric = metrics.find(metric=>metric.field===event.target.value);
    root.querySelector('.vr-chart-slot').innerHTML = trendChart(selectedVillage.scenarios[scenario], activeMetric);
  };
  const draftButton = root.querySelector('.vr-draft');
  if (draftButton) draftButton.onclick = () => onDraft({
    village: selectedVillage.village,
    text: 'डेमो सलाह। '+reviewSignal(selectedVillage.scenarios[scenario]).draft
  });
  paint();
}

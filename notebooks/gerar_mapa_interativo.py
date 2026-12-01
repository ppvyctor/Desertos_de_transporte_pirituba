"""Gera o mapa interativo de Pirituba (saida/mapa_pirituba.html).

Lê o resultado por setor que o notebook salva em saida/setores_pirituba.gpkg e as
estações de trem do GeoSampa. O HTML final é um arquivo só: abre no navegador
(precisa de internet para carregar o mapa de fundo e a biblioteca Leaflet).

Uso, a partir da raiz do repositório:
    python notebooks/gerar_mapa_interativo.py [pasta_saida] [pasta_dados]
"""
import json
import sys
import unicodedata
from pathlib import Path

import geopandas as gpd
import shapely

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "saida"
DADOS = Path(sys.argv[2]) if len(sys.argv) > 2 else RAIZ
HORAS_FUNC = 18          # horas de funcionamento usadas para converter "por dia" em "por hora"
ESTACOES_TREM = DADOS / "geoportal_estacao_trem_v2.gpkg"
DISTRITOS = DADOS / "geoportal_distrito_municipal_v2.gpkg"


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", str(s)) if unicodedata.category(c) != "Mn").lower()


# ---------------------------------------------------------------- setores
g = gpd.read_file(SAIDA / "setores_pirituba.gpkg")
total_pop = int(g["pop"].sum())
g["geometry"] = g.geometry.simplify(4)
mp = g.to_crs(4326)
mp["geometry"] = mp.geometry.apply(lambda s: shapely.set_precision(s, 1e-5))

feats = []
for _, r in mp.iterrows():
    feats.append({
        "type": "Feature",
        "geometry": json.loads(shapely.to_geojson(r.geometry)),
        "properties": {
            "id": str(r["CD_SETOR"]),
            "pop": int(r["pop"]),
            "d": int(round(r["dist_parada_m"])),                       # distância até a parada mais próxima (m)
            "f": int(round(r["freq_dia"])),                            # ônibus e trens por dia a até 500 m
            "dt": int(round(r["dist_trilho_m"])),                      # distância até a estação de trem mais próxima (m)
            "ac": round(100 * (1 - float(r["indice"])), 1),            # índice de acesso: 0 a 100, maior é melhor
            "cd": str(r["classe_dist"]),
            "cf": str(r["classe_freq"]),
            "bh": round(float(r["onibus_parada_dia"]) / HORAS_FUNC, 1),  # ônibus por hora no ponto mais próximo
            "est": str(r["estacao_prox"]),
            "pr": bool(r["prioridade_alta"]),
            "ref": str(r["parada_ref"]),
        },
    })
geo = {"type": "FeatureCollection", "features": feats}

# ---------------------------------------------------------------- estações de trem
nomes = {sem_acento(n) for n in g["estacao_prox"].unique()}
e = gpd.read_file(ESTACOES_TREM)
e = e[e["nm_estacao_metro_trem"].map(sem_acento).isin(nomes)]
e = e.drop_duplicates("nm_estacao_metro_trem").to_crs(4326)
nome_bonito = {sem_acento(n): ("Jaraguá" if sem_acento(n).startswith("jaragu") else n) for n in g["estacao_prox"].unique()}
est = [{"n": nome_bonito[sem_acento(r["nm_estacao_metro_trem"])], "lat": round(r.geometry.y, 5), "lon": round(r.geometry.x, 5)}
       for _, r in e.iterrows()]

# ---------------------------------------------------------------- distritos da cidade (visão ampliada)
import pandas as pd
rk = pd.read_csv(SAIDA / "ranking_distritos.csv", encoding="utf-8-sig")
rk["k"] = rk["NM_DIST"].map(sem_acento)
dd = gpd.read_file(DISTRITOS)
dd["k"] = dd["nm_distrito_municipal"].map(sem_acento)
dd = dd.merge(rk, on="k", how="inner")
dd = dd[dd["k"] != "pirituba"]                       # Pirituba aparece em detalhe, por setor
dd["geometry"] = dd.geometry.simplify(40)
dd = dd.to_crs(4326)
dd["geometry"] = dd.geometry.apply(lambda s: shapely.set_precision(s, 1e-4))
dist_feats = []
for _, r_ in dd.iterrows():
    dist_feats.append({
        "type": "Feature", "geometry": json.loads(shapely.to_geojson(r_.geometry)),
        "properties": {"n": str(r_["NM_DIST"]), "pop": int(r_["pop"]), "ac": round(100 * (1 - float(r_["indice"])), 1),
                       "pos": int(r_["posicao"])},
    })
dist_geo = {"type": "FeatureCollection", "features": dist_feats}
pir_pos = int(rk.loc[rk["k"] == "pirituba", "posicao"].iloc[0]); n_dist = len(rk)

html = HTML = r"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mapa de acesso ao transporte em Pirituba</title>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.css">
<style>
:root{--ink:#1c2b3a;--mut:#52606d;--blue:#3F77B4;--navy:#163b63;--sun:#E4C023;--cream:#EEF4FA;--line:#d5e0ec}
*{box-sizing:border-box}
html,body{height:100%;margin:0;font-family:"Segoe UI",system-ui,Arial,sans-serif;color:var(--ink);background:#fff}
body{display:flex}
#painel{width:370px;flex:none;height:100%;overflow-y:auto;border-right:1px solid var(--line);background:#fff;padding:16px 18px 24px}
#mapa{flex:1;height:100%}
h1{font-family:Georgia,serif;font-size:21px;color:var(--navy);margin:0 0 4px;line-height:1.2}
.sub{font-size:13px;color:var(--mut);margin:0 0 14px;line-height:1.4}
h2{font-size:12px;letter-spacing:.07em;text-transform:uppercase;color:var(--mut);margin:18px 0 8px;border-top:1px solid var(--line);padding-top:12px}
label{font-size:14px}
select{width:100%;font-size:14px;padding:7px 8px;border:1px solid #b8c6d6;border-radius:8px;background:#fff;color:var(--ink)}
.f{margin:10px 0}
.f .t{display:flex;justify-content:space-between;font-size:13.5px;margin-bottom:2px}
.f .t b{color:var(--navy);font-weight:600}
.f input[type=range]{width:100%;accent-color:var(--blue);margin:0}
.dual{position:relative;height:24px}
.dual input{position:absolute;left:0;width:100%;pointer-events:none;background:none;top:0;height:24px}
.dual input::-webkit-slider-thumb{pointer-events:auto}
.dual input::-moz-range-thumb{pointer-events:auto}
.dual .trilho{position:absolute;left:0;right:0;top:10px;height:4px;background:#cfdbe8;border-radius:2px}
.chk{display:flex;flex-wrap:wrap;gap:4px 12px;margin-top:4px}
.chk label{display:flex;align-items:center;gap:5px;font-size:13px;white-space:nowrap}
.chk i{width:12px;height:12px;border:1px solid #9aa5b1;display:inline-block}
.linha{display:flex;align-items:center;gap:8px;font-size:14px;margin:8px 0}
button{font:inherit;font-size:13.5px;padding:7px 12px;border:1px solid var(--blue);background:#fff;color:var(--blue);border-radius:8px;cursor:pointer}
button:hover{background:var(--cream)}
.res{background:var(--cream);border-radius:12px;padding:12px 14px}
.res .big{font-family:Georgia,serif;font-size:26px;color:var(--navy);line-height:1.1}
.res .big small{font-family:inherit;font-size:13px;color:var(--mut);font-weight:400}
.res table{width:100%;border-collapse:collapse;margin-top:8px}
.res td{font-size:13px;padding:4px 0;vertical-align:top;border-top:1px solid #d3dfec}
.res td.v{text-align:right;white-space:nowrap;font-weight:600;color:var(--navy)}
.bar{height:5px;background:#d3dfec;border-radius:3px;margin-top:3px;overflow:hidden}
.bar span{display:block;height:100%;background:var(--blue)}
.nota{font-size:12px;color:var(--mut);line-height:1.45;margin-top:14px}
.legenda{background:#fff;padding:10px 12px;border-radius:10px;box-shadow:0 1px 6px rgba(0,0,0,.3);font-size:13px;line-height:1.55;max-width:250px}
.legenda b{display:block;margin-bottom:3px;color:var(--navy)}
.legenda i{display:inline-block;width:14px;height:14px;margin-right:7px;vertical-align:-2px;border:1px solid #9aa5b1}
.legenda small{display:block;color:var(--mut);margin-top:4px}
.leaflet-tooltip{font-size:13px;line-height:1.5}
.estr{background:none;border:none;box-shadow:none;font-weight:700;font-size:12px;color:#111;text-shadow:0 0 3px #fff,0 0 3px #fff,0 0 3px #fff}
@media(max-width:820px){body{flex-direction:column-reverse}#painel{width:100%;height:46%;border-right:none;border-top:1px solid var(--line)}#mapa{height:54%;flex:none;width:100%}}
</style>
</head>
<body>
<div id="painel">
  <h1>Acesso ao transporte público em Pirituba</h1>
  <p class="sub">Cada setor do Censo 2022 é pintado pelo que você escolher. Os filtros escondem os setores que não servem e o resumo se atualiza.</p>

  <h2>O que mostrar</h2>
  <div class="linha"><label><input type="radio" name="vista" value="pir" checked> Só Pirituba, por setor</label></div>
  <div class="linha"><label><input type="radio" name="vista" value="cid"> Pirituba e a cidade toda (outros distritos)</label></div>
  <p class="nota" id="nota_cid" style="display:none;margin-top:4px">Fora de Pirituba, a cidade aparece por distrito, em azul, só com o índice de acesso. Pirituba está em <b>__POSPIR__º lugar entre __NDIST__ distritos</b> (1º é o melhor atendido). Os filtros e o resumo valem só para os setores de Pirituba.</p>

  <h2>Pintar Pirituba por</h2>
  <select id="metrica"></select>

  <h2>O que está no mapa agora</h2>
  <div class="res" id="res"></div>

  <h2>Filtros</h2>
  <div class="f"><div class="t"><span>Índice de acesso (0 a 100)</span><b id="v_ac"></b></div>
    <div class="dual"><div class="trilho"></div><input type="range" id="ac_min" min="60" max="100" step="1" value="60"><input type="range" id="ac_max" min="60" max="100" step="1" value="100"></div></div>
  <div class="f"><div class="t"><span>Ônibus e trens por dia a até 500 m</span><b id="v_f"></b></div>
    <div class="dual"><div class="trilho"></div><input type="range" id="f_min" min="0" max="19000" step="100" value="0"><input type="range" id="f_max" min="0" max="19000" step="100" value="19000"></div></div>
  <div class="f"><div class="t"><span>Distância até a parada mais próxima</span><b id="v_d"></b></div>
    <input type="range" id="d_max" min="50" max="450" step="10" value="450"></div>
  <div class="f"><div class="t"><span>Distância até a estação de trem</span><b id="v_dt"></b></div>
    <input type="range" id="dt_max" min="500" max="2800" step="100" value="2800"></div>
  <div class="f"><div class="t"><span>Classe pela distância</span></div><div class="chk" id="chk_cd"></div></div>
  <div class="f"><div class="t"><span>Classe pela quantidade de ônibus e trens</span></div><div class="chk" id="chk_cf"></div></div>
  <div class="f"><div class="t"><span>Estação de trem mais próxima</span></div><select id="est"></select></div>
  <div class="linha"><label><input type="checkbox" id="so_pr"> Só os 40 setores prioritários</label></div>
  <div class="linha"><label><input type="checkbox" id="mostra_pr"> Contornar os setores prioritários</label></div>
  <div class="linha"><label><input type="checkbox" id="mostra_est" checked> Mostrar estações de trem</label></div>
  <button id="limpar">Limpar filtros</button>

  <p class="nota"><b>Como ler.</b> O índice de acesso junta distância e quantidade de ônibus e trens em uma nota de 0 a 100, comparada com a cidade de São Paulo (100 menos a nota combinada do relatório). Pirituba fica entre 64 e 98. As classes dividem os moradores da cidade em 50% melhores, 30%, 10% e 10% piores. A distância é em linha reta, do centro do setor, e a quantidade é de um dia útil.</p>
</div>
<div id="mapa"></div>

<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.js"></script>
<script>
const GEO = __GEO__;
const EST = __EST__;
const DIST = __DIST__;
const AZUL = ["#1d4d82","#4f84bd","#8fb4d9","#c5d9ec","#eaf1f8"];      // do pior ao melhor, só para os outros distritos
const LIM_DIST = [85,88,90,92], ROT_DIST = ["Menos de 85","85 a 88","88 a 90","90 a 92","Mais de 92"];
const TOTAL_POP = __TOTAL__;
const N_SETORES = GEO.features.length;
const CLASSES = ["Bem atendido","Atendimento regular","Atenção","Deserto relativo"];
const COR_CLASSE = {"Bem atendido":"#ffffb2","Atendimento regular":"#fecc5c","Atenção":"#fd8d3c","Deserto relativo":"#bd0026"};
const RAMPA = ["#ffffb2","#fecc5c","#fd8d3c","#e31a1c","#800026"];   // do melhor ao pior
const br = (n, d=0) => Number(n).toLocaleString("pt-BR",{maximumFractionDigits:d,minimumFractionDigits:d});

// Cada medida: limites (valor <= limite cai na faixa), rótulos e se valor alto é bom
const METRICAS = {
  ac:  {nome:"Índice de acesso (0 a 100, maior é melhor)", v:p=>p.ac, lim:[80,85,90,95], alto_bom:true,
        rot:["Menos de 80","80 a 85","85 a 90","90 a 95","Mais de 95"], un:"pontos"},
  d:   {nome:"Distância até a parada mais próxima", v:p=>p.d, lim:[100,150,200,300], alto_bom:false,
        rot:["Até 100 m","100 a 150 m","150 a 200 m","200 a 300 m","Mais de 300 m"]},
  f:   {nome:"Ônibus e trens por dia a até 500 m", v:p=>p.f, lim:[2000,4000,6000,10000], alto_bom:true,
        rot:["Até 2.000","2.000 a 4.000","4.000 a 6.000","6.000 a 10.000","Mais de 10.000"]},
  bh:  {nome:"Ônibus por hora no ponto mais próximo", v:p=>p.bh, lim:[2,5,10,20], alto_bom:true,
        rot:["Até 2 por hora","2 a 5","5 a 10","10 a 20","Mais de 20"]},
  dt:  {nome:"Distância até a estação de trem", v:p=>p.dt, lim:[500,1000,1500,2000], alto_bom:false,
        rot:["Até 500 m","500 m a 1 km","1 a 1,5 km","1,5 a 2 km","Mais de 2 km"]},
  cd:  {nome:"Classe pela distância", cat:true, v:p=>p.cd},
  cf:  {nome:"Classe pela quantidade de ônibus e trens", cat:true, v:p=>p.cf},
};

function corDe(m, p){
  const M = METRICAS[m];
  if (M.cat) return COR_CLASSE[M.v(p)];
  const v = M.v(p); let i = M.lim.findIndex(l => v <= l); if (i < 0) i = M.lim.length;
  return M.alto_bom ? RAMPA[4 - i] : RAMPA[i];
}

// ------------------------------------------------------------ estado e filtros
const $ = id => document.getElementById(id);
const E = {metrica:"cd", vista:"pir"};
const selMetrica = $("metrica");
for (const k of ["cd","cf","ac","d","f","bh","dt"]) selMetrica.add(new Option(METRICAS[k].nome, k));
selMetrica.value = E.metrica;
for (const c of CLASSES){
  for (const [id,k] of [["chk_cd","cd"],["chk_cf","cf"]]){
    const l = document.createElement("label");
    l.innerHTML = `<input type="checkbox" data-k="${k}" value="${c}" checked><i style="background:${COR_CLASSE[c]}"></i>${c}`;
    $(id).appendChild(l);
  }
}
const ests = [...new Set(GEO.features.map(f => f.properties.est))].sort();
$("est").add(new Option("Todas","")); for (const n of ests) $("est").add(new Option(n.startsWith("Jaragu") ? "Jaraguá (fora do distrito)" : n, n));

function lerFiltros(){
  const F = {};
  F.acMin = +$("ac_min").value; F.acMax = +$("ac_max").value;
  F.fMin = +$("f_min").value; F.fMax = +$("f_max").value;
  F.dMax = +$("d_max").value; F.dtMax = +$("dt_max").value;
  F.cd = new Set([...document.querySelectorAll('input[data-k="cd"]:checked')].map(x => x.value));
  F.cf = new Set([...document.querySelectorAll('input[data-k="cf"]:checked')].map(x => x.value));
  F.est = $("est").value; F.soPr = $("so_pr").checked;
  return F;
}
function passa(p, F){
  return p.ac >= F.acMin && p.ac <= F.acMax
      && p.f >= F.fMin && (F.fMax >= 19000 || p.f <= F.fMax)
      && p.d <= F.dMax && p.dt <= F.dtMax
      && F.cd.has(p.cd) && F.cf.has(p.cf)
      && (!F.est || p.est === F.est) && (!F.soPr || p.pr);
}
function rotulosFiltros(F){
  $("v_ac").textContent = `${F.acMin} a ${F.acMax}`;
  $("v_f").textContent = (F.fMin === 0 && F.fMax >= 19000) ? "sem limite" : `${br(F.fMin)} a ${F.fMax >= 19000 ? "sem limite" : br(F.fMax)}`;
  $("v_d").textContent = F.dMax >= 450 ? "sem limite" : `até ${F.dMax} m`;
  $("v_dt").textContent = F.dtMax >= 2800 ? "sem limite" : `até ${br(F.dtMax)} m`;
}

// ------------------------------------------------------------ mapa
const mapa = L.map("mapa",{zoomControl:true}).setView([-23.488,-46.735],14);
L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
  {attribution:"Mapa de fundo: Esri, HERE, Garmin, &copy; colaboradores do OpenStreetMap", maxNativeZoom:16, maxZoom:18}).addTo(mapa);

function dica(p){
  const un = (n, s, pl) => `${br(n)} ${n === 1 ? s : pl}`;
  return `<b>Setor ${p.id}</b><br>${un(p.pop,"morador","moradores")}` +
    `<br>Parada mais próxima: ${p.d} m` +
    `<br>Ônibus no ponto mais próximo: ${br(p.bh,1)} por hora` +
    `<br>Ônibus e trens por dia a até 500 m: ${br(p.f)}` +
    `<br>Estação ${p.est}: ${br(p.dt)} m` +
    `<br>Índice de acesso: ${br(p.ac,1)}` +
    `<br>Pela distância: ${p.cd}<br>Pela quantidade: ${p.cf}` + (p.pr ? `<br><b>Setor prioritário</b>` : "");
}
let F = lerFiltros();
function corDistrito(p){ let i = LIM_DIST.findIndex(l => p.ac <= l); if (i < 0) i = LIM_DIST.length; return AZUL[i]; }
const camadaDist = L.geoJSON(DIST, {
  style: f => ({fillColor:corDistrito(f.properties), fillOpacity:.75, color:"#6b7f95", weight:.8}),
  onEachFeature: (f, l) => {
    const p = f.properties;
    l.bindTooltip(`<b>${p.n}</b><br>${br(p.pop)} moradores<br>Índice de acesso: ${br(p.ac,1)}<br>${p.pos}º de __NDIST__ distritos`, {sticky:true});
    l.on("mouseover", () => l.setStyle({weight:2.2, color:"#1f2933"}));
    l.on("mouseout", () => l.setStyle({weight:.8, color:"#6b7f95"}));
  }
});
const camada = L.geoJSON(GEO, {
  style: f => estilo(f),
  onEachFeature: (f, l) => {
    l.bindTooltip(() => dica(f.properties), {sticky:true});
    l.on("mouseover", () => l.setStyle({weight:2.6, color:"#1f2933"}));
    l.on("mouseout", () => l.setStyle(estilo(f)));
  }
}).addTo(mapa);
const limitesPir = camada.getBounds();
mapa.fitBounds(limitesPir, {padding:[10,10]});

function estilo(f){
  const p = f.properties, ok = passa(p, F), pr = $("mostra_pr").checked && p.pr;
  if (!ok) return {fillColor:"#dfe5ec", fillOpacity:.22, color:"#aab6c3", weight:.3};
  return {fillColor:corDe(E.metrica, p), fillOpacity:.8, color: pr ? "#163b63" : "#52606d", weight: pr ? 2.4 : .5};
}

const camadaEst = L.layerGroup(EST.map(s =>
  L.circleMarker([s.lat, s.lon], {radius:7, color:"#fff", weight:2, fillColor:"#111", fillOpacity:1})
    .bindTooltip("Estação " + s.n, {permanent:true, direction:"right", offset:[8,0], className:"estr"}))).addTo(mapa);

// legenda que muda com a medida
const leg = L.control({position:"bottomright"});
leg.onAdd = () => { const d = L.DomUtil.create("div","legenda"); d.id = "leg"; return d; };
leg.addTo(mapa);
function desenhaLegenda(){
  const M = METRICAS[E.metrica]; let h = `<b>${M.nome}</b>`;
  if (M.cat) for (const c of CLASSES) h += `<i style="background:${COR_CLASSE[c]}"></i>${c}<br>`;
  else for (let i = 0; i < 5; i++){
    const cor = M.alto_bom ? RAMPA[4-i] : RAMPA[i];
    h += `<i style="background:${cor}"></i>${M.rot[i]}<br>`;
  }
  h += `<i style="background:#dfe5ec"></i>Fora dos filtros`;
  if (E.vista === "cid"){
    h += `<b style="margin-top:8px">Outros distritos: índice de acesso</b>`;
    for (let i = 0; i < 5; i++) h += `<i style="background:${AZUL[i]}"></i>${ROT_DIST[i]}<br>`;
  }
  h += `<small>Passe o mouse sobre um setor.</small>`;
  $("leg").innerHTML = h;
}

// ------------------------------------------------------------ resumo
function medianaPond(arr){   // arr: [valor, peso]
  const a = arr.slice().sort((x,y) => x[0]-y[0]); const t = a.reduce((s,x) => s+x[1], 0); let c = 0;
  for (const [v,w] of a){ c += w; if (c >= t/2) return v; } return 0;
}
function resumo(){
  const sel = GEO.features.map(f => f.properties).filter(p => passa(p, F));
  const pop = sel.reduce((s,p) => s+p.pop, 0);
  const linha = (rot, n, base) => `<tr><td>${rot}${base ? `<div class="bar"><span style="width:${Math.min(100,100*n/base)}%"></span></div>` : ""}</td>` +
      `<td class="v">${br(n)}${base ? `<br><span style="font-weight:400;color:#52606d">${br(100*n/base,0)}%</span>` : ""}</td></tr>`;
  if (!sel.length){ $("res").innerHTML = `<div class="big">Nenhum setor<br><small>Afrouxe algum filtro.</small></div>`; return; }
  const soma = fn => sel.filter(fn).reduce((s,p) => s+p.pop, 0);
  const acMed = sel.reduce((s,p) => s+p.ac*p.pop, 0) / pop;
  const fMed = medianaPond(sel.map(p => [p.f, p.pop]));
  const bMed = medianaPond(sel.map(p => [p.bh, p.pop]));
  $("res").innerHTML =
    `<div class="big">${br(pop)} <small>moradores (${br(100*pop/TOTAL_POP,0)}% de Pirituba)</small></div>` +
    `<div style="font-size:13px;color:#52606d;margin-top:2px">${br(sel.length)} de ${br(N_SETORES)} setores</div>` +
    `<table>` +
    linha("Moradores com parada de ônibus a até 200 m", soma(p => p.d <= 200), pop) +
    linha("Moradores com parada de ônibus a até 300 m", soma(p => p.d <= 300), pop) +
    linha("Moradores com parada de ônibus a até 500 m", soma(p => p.d <= 500), pop) +
    linha("Moradores com estação de trem a até 500 m", soma(p => p.dt <= 500), pop) +
    linha("Moradores com estação de trem a até 1 km", soma(p => p.dt <= 1000), pop) +
    linha("Em deserto relativo pela distância", soma(p => p.cd === "Deserto relativo"), pop) +
    linha("Em deserto relativo pela quantidade", soma(p => p.cf === "Deserto relativo"), pop) +
    `<tr><td>Índice de acesso médio</td><td class="v">${br(acMed,1)}</td></tr>` +
    `<tr><td>Ônibus e trens por dia a 500 m (mediana)</td><td class="v">${br(fMed)}</td></tr>` +
    `<tr><td>Ônibus por hora no ponto mais próximo (mediana)</td><td class="v">${br(bMed,1)}</td></tr>` +
    `</table>`;
}

function atualiza(){
  F = lerFiltros(); E.metrica = selMetrica.value;
  const vista = document.querySelector('input[name="vista"]:checked').value;
  if (vista !== E.vista){
    E.vista = vista;
    if (vista === "cid"){ camadaDist.addTo(mapa); camadaDist.bringToBack(); mapa.fitBounds(camadaDist.getBounds().extend(limitesPir), {padding:[10,10]}); }
    else { mapa.removeLayer(camadaDist); mapa.fitBounds(limitesPir, {padding:[10,10]}); }
    $("nota_cid").style.display = vista === "cid" ? "block" : "none";
  }
  rotulosFiltros(F); camada.setStyle(estilo); desenhaLegenda(); resumo();
  estacoes();
}
// com o mapa afastado (visão da cidade) os nomes das estações se amontoam: só aparecem de perto
function estacoes(){
  if ($("mostra_est").checked && mapa.getZoom() >= 13) camadaEst.addTo(mapa); else mapa.removeLayer(camadaEst);
}
mapa.on("zoomend", estacoes);
// os dois cursores de cada faixa não se cruzam
function prende(a, b){ $(a).addEventListener("input", () => { if (+$(a).value > +$(b).value) $(a).value = $(b).value; });
                       $(b).addEventListener("input", () => { if (+$(b).value < +$(a).value) $(b).value = $(a).value; }); }
prende("ac_min","ac_max"); prende("f_min","f_max");
for (const el of document.querySelectorAll("#painel input, #painel select")) el.addEventListener("input", atualiza);
$("limpar").addEventListener("click", () => {
  for (const [i,v] of [["ac_min",60],["ac_max",100],["f_min",0],["f_max",19000],["d_max",450],["dt_max",2800]]) $(i).value = v;
  for (const c of document.querySelectorAll('input[type=checkbox][data-k]')) c.checked = true;
  $("est").value = ""; $("so_pr").checked = false; atualiza();
});
atualiza();
</script>
</body>
</html>
"""

html = (html.replace("__GEO__", json.dumps(geo, ensure_ascii=False, separators=(",", ":")))
            .replace("__EST__", json.dumps(est, ensure_ascii=False))
            .replace("__DIST__", json.dumps(dist_geo, ensure_ascii=False, separators=(",", ":")))
            .replace("__POSPIR__", str(pir_pos)).replace("__NDIST__", str(n_dist))
            .replace("__TOTAL__", str(total_pop)))
destino = SAIDA / "mapa_pirituba.html"
destino.write_text(html, encoding="utf-8")
print(f"Mapa salvo em {destino} ({destino.stat().st_size / 1024:.0f} KB), {len(feats)} setores, {len(dist_feats)} distritos, {len(est)} estações")

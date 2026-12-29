import assert from 'node:assert/strict';
import test from 'node:test';
import {studioProducts} from '../ejetor.mjs';
import {thermoStudio} from '../termo.mjs';
import {coloringStudio} from '../colorir.mjs';

// Regressão da publicação de 2026-12-29: o PR #318 mudou no ejetor.mjs os
// trechos gerados para as abas e o rodapé (ex.: '!(afNameProduct(o.id)||
// afNovosNoImage(o.id))&&...'), mas o termo.mjs continuou procurando a forma
// antiga ('!(afNameProduct(o.id))&&...'). A cadeia lançava "Versão
// incompatível com termomoldagem" sobre o bundle real e o editor servia
// erro 1101. Os testes do PR #318 não exercitavam a cadeia de transformações.
//
// Fixture mínimo: só os marcadores que as três transformações procuram no
// bundle de produção (estudio-BCrS_WZV.js), um por item, extraídos do bundle
// real — sem commitar os 811 KB. Se um módulo passar a procurar um marcador
// novo, este teste falha e o fixture deve ser atualizado a partir do bundle
// vigente.
const marcadores=[
 "ax=Yu[\"cortador-carimbo\"];",
 "\"/assets/estudio-3d/model-worker-WywWKGfq.js\"",
 "vy=()=>({generator:ax.id,settings:{...ax.defaults},art:Ly,project:null})",
 "const IC={cortador:",
 "color:IC[d.id],x:h",
 "function BC(o,e){if(!o)return[];",
 "Math.max(_,g*1.6,45),E=new Nm",
 "E.position.set(x*.44,-x*.76,x*.75)",
 "A.target.set(0,0,3),A.enableDamping",
 "A.target.set(0,0,3),A.update()",
 "et=Math.max(x*.46,x*.61/at)",
 "d=r?-1.18:.74,h=r?Math.PI:-1.09",
 "const x=Math.max(60,...e.map",
 "K=(et,st,G)=>{const $=st*O-et*C;",
 "const et=!!(l&&I.engravingDepth);",
 "xt.fill(hE(I,wt),wt*3,wt*3+9)",
 "new DT({color:I.color,",
 "r&&et.engravingDepth?hE(et,G):1",
 "H=[et.color>>16&255,et.color>>8&255,et.color&255]",
 "zt=ox(ct.pixels,145,!1)",
 "i({...ct,paths:zt})",
 "function Be(j,gt){",
 "const ct=ox(e.pixels,j,gt);i({...e,paths:ct})",
 "e.pixels&&w.createElement(w.Fragment,null,w.createElement(\"label\",{className:\"range-field\"}",
 "i(Ly),I(\"\")",
 "function WC({generator:o,",
 "setSettings:l,result:u,pending:d",
 "const[S,y]=Qt.useState(\"medidas\")",
 "xy=o=>JSON.stringify([o.generator,o.settings,o.art.paths",
 "\"Imagem\")),w.createElement(\"div\",{className:\"settings-content\"}",
 "G=Qt.useRef(i);G.current=i;",
 "function Jt(){const F=vy();",
 "function ce(F){const Z=F.content,",
 "w.createElement(WC,{generator:Yu[i.generator]",
 "w.createElement(\"div\",{className:\"workspace-title\"}",
 "setSettings:F=>r(Z=>({...Z,settings:F(Z.settings)}))",
 "w.createElement(\"section\",{className:\"art-section\"}",
 "w.createElement(\"button\",{type:\"button\",className:S===\"imagem\"",
 "\"Essencial\"),w.createElement(\"button\",{type:\"button\",className:S===\"peca\"",
 "onClick:()=>y(\"peca\")},\"Peças\"",
 "className:\"button outline save-button\",type:\"button\",onClick:_",
 "w.createElement(\"div\",{className:\"fields\",\"data-section\":\"medidas\"",
 "w.createElement(\"div\",{className:\"fields\",\"data-section\":\"imagem\"",
 "[z,P]=Qt.useState(\"kit\")",
 "Tt=_t?z:\"kit\"",
 "be=[[\"kit\",\"Conjunto\"]",
 "w.createElement(\"div\",{className:\"preview-tabs\"",
 "Zt?u.parts:null",
 "w.createElement(\"div\",{className:\"preview-footer\"}",
 "_t?_t.label:`${V} peças prontas`",
 "V===2?\"Ambos os STLs em ZIP\"",
 "`Os ${V} STLs estão no ZIP.`",
 "V===3?\"Cortador, carimbo e puxador\":\"Cortador e carimbo\"",
 "St=_t?!!_t.engravingDepth:",
 "some(j=>j.engravingDepth),Pt=",
 "const Tt={..._t.defaults,...Z.settings};",
 "const $=xy(i),Y=l?.key!==$;",
 "function L(j=null){if(!te||!E)return;",
 "type:\"button\",onClick:()=>L()",
 "type:\"button\",onClick:()=>L(j.id)",
 "const gt=YC(g||e.name);",
 "gt+\"-\"+j+\".stl\"",
 "gt+\"-\"+zt.id+\".stl\"",
 "A.maxPolarAngle=l?",
 "Math.min(N/x*.93,X/x*1.4)*_",
 "Math.max(r?-1.51:.16,m+",
 "roughness:.64,metalness:.02,vertexColors:et}",
 "if(xt>=0)continue;",
 "label:gt,value:r[j],min:ct",
 "_t?z:\"kit\",Mt=",
 "b(\"smoothing\",\"Simplificação\",0,.5,.01)",
 "\"Contraste da arte \",w.createElement(\"output\"",
 "w.createElement(mr,{label:\"Inverter traço e fundo\"",
 "label:\"Espelhar o carimbo\",help:\"Mantém o texto legível na marca.\""
];

test('cadeia do editor transforma os marcadores do bundle real sem lançar',()=>{
 const bundle=marcadores.join('\n;\n');
 const saida=coloringStudio(thermoStudio(studioProducts(bundle)));
 for(const id of ['topo-bolo','cortador-letras','placa-qr-pix','litofania',
  'chaveiro-logo','suporte-celular','termomoldagem','placa-colorir'])
  assert.ok(saida.includes(id),id);
 // As condições das ferramentas novas sobrevivem às transformações seguintes.
 assert.ok(saida.includes('afNovosNoImage(o.id)'));
 assert.ok(saida.includes('afNovosProduct(o.id)'));
});

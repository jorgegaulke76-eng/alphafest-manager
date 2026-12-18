// Cabeçalho comum aos Workers do Estúdio. A ordem segue a página inicial.
export const PLANS='/estudio-3d/pagamentos/planos/';
export const ACCOUNT='/estudio-3d/conta/';
const sections=[
 ['Início','/#inicio'],['Categorias','/#categorias'],['Produtos','/#produtos'],
 ['Serviços','/#servicos'],['Estúdio 3D','/estudio-3d/'],['Quem Somos','/#quem-somos'],
 ['Contato','/#contato'],['Galeria','/#galeria'],['Depoimentos','/#depoimentos'],
 ['Dicas &amp; Inspirações','/#dicas-alphafest'],['Novidades &amp; Ofertas','/#novidades-alphafest'],
 ['Para Empresas','/empresas/'],['CRIAÊ Oficinas Personalizadas','/criae/']
];
export function siteHeader(current='/estudio-3d/',home=false){
const navigation=sections.map(([label,href],i)=>{
 const size=i===3?'medium':i===5||i===6||i===7||i===8?'wide':i>8?'full':'always';
 const active=href===current?' aria-current="location"':'';
 return {size,html:'<a class="af-'+size+'" href="'+href+'"'+active+'>'+label+'</a>'};
});
const more=navigation.filter(item=>item.size!=='always').map(item=>item.html).join('');
return `<div class="af-top" role="banner">
 <div class="af-brandrow">
  <a class="af-home" href="/#inicio" aria-label="AlphaFest, página inicial"><img src="/assets/img/96ca9a5f43a7aa0b57b8f805.jpg" alt="AlphaFest Personalizados e Balões" width="450" height="104"></a>
  <form class="af-find" role="search" id="hf48-header-search" action="${home?'/':'/estudio-3d/buscar/'}" method="get"><input type="search" id="hf48-header-search-input" name="busca" maxlength="120" placeholder="O que você está procurando?" aria-label="Buscar produtos no site" required><button type="submit">Buscar</button></form>
  <a class="af-whats" href="https://wa.me/5511972949533?text=Ol%C3%A1%21%20Vim%20pelo%20site%20da%20AlphaFest%20e%20gostaria%20de%20fazer%20um%20or%C3%A7amento." target="_blank" rel="noopener noreferrer">💬 Falar no WhatsApp</a>
 </div>
 <nav class="af-sections" aria-label="Navegação principal"><div class="af-row">
  ${navigation.map(item=>item.html).join('')}
  <details class="af-more"><summary>Mais</summary><div>${more}</div></details>
 </div></nav>
</div>`;
}
export const header=siteHeader();

const studio=[['Editor 3D','/estudio-3d/'],['Planos',PLANS],['Minha conta',ACCOUNT],['Ajuda','/estudio-3d/central/ajuda/']];
export function studioHeader(current){
 return header+'<nav class="af-local" aria-label="Estúdio 3D">'+studio.map(([name,path])=>
   '<a href="'+path+'"'+(name===current?' aria-current="page"':'')+'>'+name+'</a>').join('')+'</nav>';
}

// The plan code only controls presentation. The checkout still requires a separate POST.
const labels={project:'Projeto avulso',weekly:'Semanal',monthly:'Mensal',annual:'Anual'};
export function selection(req){
 const plan=new URL(req.url).searchParams.get('plano');
 return Object.hasOwn(labels,plan)?{plan,label:labels[plan],query:'?plano='+plan}:null;
}
export function afterLogin(req,fallback){
 const chosen=selection(req);
 return chosen?PLANS+chosen.query+'#'+chosen.plan:fallback;
}

export const headerStyle=`<style>
.af-top,.af-top *,.af-local,.af-local *{box-sizing:border-box}
.af-top,.af-local{font:16px Inter,Arial,Helvetica,sans-serif;letter-spacing:normal;text-align:left}
.af-top{position:sticky;top:0;z-index:30;background:linear-gradient(90deg,#0878d7,#079de5 58%,#10b4e8);color:white;box-shadow:0 6px 14px #053e751a}
.af-brandrow,.af-row,.af-local{display:flex;align-items:center;margin:auto;max-width:1400px}
.af-brandrow{padding:8px 28px;gap:28px;min-height:116px}
.af-home{flex:0 0 455px;display:flex;align-items:center}
.af-home img{display:block;width:450px;height:104px;object-fit:contain;object-position:left center;filter:drop-shadow(0 3px 6px #00376924)}
.af-top .af-find{display:flex;align-items:center;flex:1 1 430px;max-width:520px;height:48px;border-radius:15px;border:1px solid #ffffffe0;background:white;box-shadow:0 3px 12px #002c5c1a;margin:0;padding:0;overflow:hidden}
.af-find input,.af-find button{width:auto;border:0;margin:0;border-radius:0;padding:0 16px;background:white;flex:1;min-width:0;color:#17324e;font:14px Arial}
.af-find button{cursor:pointer;flex:none;align-self:stretch;font:900 13.33px Arial;padding:0 20px;color:white;background:linear-gradient(135deg,#0678df,#14b9f4)}
.af-top .af-whats{display:inline-flex;align-items:center;justify-content:center;flex:none;margin-left:auto;text-decoration:none;color:white;font-weight:900;padding:13px 18px;white-space:nowrap;background:#25d366;box-shadow:0 6px 16px #12563033;border-radius:14px}
.af-top .af-sections{display:block;padding:0;margin:0;border-top:1px solid #ffffff29}
.af-row{padding:0 24px;justify-content:space-between;min-height:41px}
.af-row a,.af-row summary,.af-local a{display:flex;align-items:center;justify-content:center;white-space:nowrap;color:white;text-decoration:none;cursor:pointer;font:850 13px/1.2 Inter,Arial,Helvetica,sans-serif;padding:12px 7px;border-radius:7px}
.af-row>a[aria-current]{box-shadow:inset 0 -3px #ffdb4f;border-radius:0;background:#ffffff1c}
.af-row a:hover,.af-row summary:hover{background:#00508c55}
.af-top :focus-visible,.af-local a:focus-visible{outline:3px solid #ffdc54;outline-offset:-3px}
.af-row .af-more{position:relative;background:none;padding:0;margin:0;border:0;box-shadow:none;display:none}
.af-more summary{list-style:none;gap:7px;background:#ffffff21}
.af-more summary::-webkit-details-marker{display:none}
.af-more summary:after{content:"";width:6px;height:6px;border:solid;border-width:0 2px 2px 0;transform:translateY(-2px) rotate(45deg)}
.af-more[open] summary:after{transform:translateY(2px) rotate(225deg)}
.af-more>div{position:absolute;z-index:1;top:calc(100% + 4px);right:0;width:min(274px,93vw);max-height:calc(100dvh - 180px);overflow:auto;background:#fff;padding:6px;box-shadow:0 10px 30px #04295538;border:1px solid #dceafa;border-radius:12px}
.af-more a{color:#0b518d;justify-content:flex-start;font-size:14px;padding:12px;white-space:normal}
.af-more a:hover,.af-more a[aria-current]{background:#eaf5ff}
.af-more a[aria-current]{box-shadow:inset 3px 0 #0678df}
.af-more:has(.af-full[aria-current]) summary{box-shadow:inset 0 -3px #ffdb4f}
@media(max-width:900px){.af-more:has(.af-wide[aria-current]) summary{box-shadow:inset 0 -3px #ffdb4f}}
@media(max-width:620px){.af-more:has(.af-medium[aria-current]) summary{box-shadow:inset 0 -3px #ffdb4f}}
.af-local{max-width:1140px;gap:5px;border-bottom:1px solid #d2e6f9;padding:13px 0;margin:0 auto}
.af-local a{color:#345879;padding:10px 14px;font-size:14px}
.af-local a[aria-current],.af-local a:hover{background:#e4f2ff;color:#0061ae}
@media(max-width:1299px){
 .af-row .af-more{display:block}.af-row>.af-full,.af-more .af-wide,.af-more .af-medium{display:none}
 .af-local{padding-inline:16px}
}
@media(max-width:1100px){
 .af-brandrow{min-height:100px}.af-home{flex-basis:360px}.af-home img{width:355px;height:88px}
}
@media(max-width:900px){
 .af-brandrow{min-height:84px}.af-top .af-find{display:none}.af-home{flex-basis:280px}.af-home img{width:275px;height:74px}
 .af-row>.af-wide{display:none}.af-more .af-wide{display:flex}
}
@media(max-width:620px){
 .af-brandrow{padding:6px 8px;min-height:74px;gap:7px}.af-home{flex:1;min-width:0}.af-home img{width:min(205px,61vw);max-width:100%;height:64px}
 .af-top .af-whats{font-size:10px;padding:10px}
 .af-row{min-height:32px;padding:0 5px}.af-row>.af-medium{display:none}.af-more .af-medium{display:flex}
 .af-row>a,.af-row summary{font-size:9.7px;padding:10px 5px}
 .af-local{gap:0;padding:9px 6px;justify-content:space-evenly}.af-local a{font-size:12px;padding:10px 7px}
}
</style>`;

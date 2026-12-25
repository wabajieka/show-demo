#!/usr/bin/env python3
"""从主版本 main-screen-v2.html 生成两个不同风格的主题版本（功能完全一致，只是视觉不同）。"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "mockups" / "main-screen-v2.html"


def apply_reps(s, reps):
    for a, b in reps:
        s = s.replace(a, b)
    return s


def swap_between(s, start, end, repl):
    i = s.index(start)
    j = s.index(end, i)
    return s[:i] + repl + s[j:]


def main():
    base = SRC.read_text(encoding="utf-8")

    # ---- 主版本小修：对比度 + 最小字号 ----
    base = base.replace(
        "display:flex;align-items:center;justify-content:center;font-family:var(--mono);font-size:11.5px;color:var(--dim2);",
        "display:flex;align-items:center;justify-content:center;font-family:var(--mono);font-size:11.5px;color:var(--dim);",
    )
    base = base.replace(
        ".clock small{color:var(--dim2);font-size:12px;letter-spacing:.14em;margin-left:10px}",
        ".clock small{color:var(--dim);font-size:12.5px;letter-spacing:.14em;margin-left:10px}",
    )
    base = base.replace(
        "display:flex;align-items:center;gap:8px;font-size:12.5px;letter-spacing:.12em;color:var(--dim);",
        "display:flex;align-items:center;gap:8px;font-size:13px;letter-spacing:.12em;color:var(--dim);",
    )
    SRC.write_text(base, encoding="utf-8")

    # 保护 .mock 场景区（浅色版里保留原来的深色视频观感与青色线稿）
    m0 = base.index('<div class="mock">')
    m1 = base.index('<video id="live"')
    mock_block = base[m0:m1]

    # ================= 版本 A：黑金 =================
    gold_reps = [
        ("%2322D3EE", "%23E3C078"),
        ("#22D3EE", "#E3C078"),
        ("#0E7490", "#7A5A24"),
        ("#FF6A00", "#D9603A"),
        ("#F5A524", "#F0C877"),
        ("rgba(34,211,238,", "rgba(227,192,120,"),
        ("rgba(255,106,0,", "rgba(217,96,58,"),
        ("rgba(14,22,32,", "rgba(36,29,17,"),
        ("rgba(6,10,16,", "rgba(18,14,8,"),
        ("rgba(5,8,13,", "rgba(14,11,6,"),
        ("rgba(8,14,22,", "rgba(26,20,12,"),
        ("rgba(16,26,38,", "rgba(30,23,13,"),
        ("#04060A", "#0B0805"),
        ("#04070B", "#0F0B07"),
        ("#060A10", "#120D08"),
        ("#080D14", "#100B07"),
        ("#E9EFF7", "#F4EBDC"),
        ("#8695A8", "#B5A78D"),
        ("#546274", "#857355"),
        ("rgba(255,255,255,", "rgba(255,245,230,"),
        # WebGL 着色 ramp（青→金）
        ("vec3 cy = vec3((8.0+232.0*f*f*f)/255.0, (56.0+194.0*f)/255.0, (74.0+181.0*f)/255.0);",
         "vec3 cy = vec3((40.0+200.0*f)/255.0, (34.0+166.0*f)/255.0, (12.0+86.0*f)/255.0);"),
        ("vec3 orr = vec3((150.0+105.0*f)/255.0, (58.0+110.0*f)/255.0, (4.0+40.0*f)/255.0);",
         "vec3 orr = vec3((140.0+100.0*f)/255.0, (44.0+90.0*f)/255.0, (12.0+40.0*f)/255.0);"),
        ("Math.round(8+232*f*f*f)", "Math.round(40+200*f)"),
        ("Math.round(56+194*f)", "Math.round(34+166*f)"),
        ("Math.round(74+181*f)", "Math.round(12+86*f)"),
        ("Math.round(150+105*f)", "Math.round(140+100*f)"),
        ("Math.round(58+110*f)", "Math.round(44+90*f)"),
        ("Math.round(4+40*f)", "Math.round(12+40*f)"),
    ]
    gold = apply_reps(base, gold_reps)
    gold_override = """  /* ============ 主题：黑金典藏 ============ */
  html,body{background:#050402}
  #stage{background:
    radial-gradient(1100px 700px at 50% -8%, rgba(227,192,120,.08), transparent 62%),
    radial-gradient(900px 620px at 96% 108%, rgba(217,96,58,.07), transparent 64%),
    radial-gradient(900px 620px at 2% 100%, rgba(227,192,120,.05), transparent 60%),
    #0B0805;}
  #stage::before,#stage::after,.grain{display:none}
  .card,.cam,.pill,.viewport{clip-path:none;border-radius:2px}
  .card{background:linear-gradient(160deg,rgba(36,29,17,.92),rgba(12,9,5,.95));border-color:rgba(227,192,120,.18);
    box-shadow:inset 0 0 0 1px rgba(227,192,120,.04)}
  .card::before,.card::after{display:none}
  .cam{background:linear-gradient(150deg,rgba(36,29,17,.88),rgba(12,9,5,.95));border-color:rgba(227,192,120,.16)}
  .pill{background:rgba(227,192,120,.05);border-color:rgba(227,192,120,.2)}
  .ch .sq{background:var(--amber);box-shadow:0 0 10px rgba(240,200,119,.6)}
  .frame i{border-color:rgba(227,192,120,.35)}
  .viewport{border-color:rgba(227,192,120,.25)}
  header{background:linear-gradient(180deg,rgba(20,15,9,.95),rgba(20,15,9,.3) 78%,transparent)}
  .clock,.g .val b,.cv .v,.safe .v,.pose .v,.twin-hud .badge b{font-family:Georgia,"Times New Roman",serif}

  /* ===== 结构：沉浸式影厅（满屏视频 + 暗金玻璃侧栏 + 浮空步进条） ===== */
  #stage main{padding:0;gap:0;grid-template-columns:356px minmax(0,1fr) 340px;grid-template-rows:minmax(0,1fr)}
  #stage main > aside.col{position:relative;z-index:3;padding:14px 0 12px;min-height:0}
  #stage main > aside.col:first-child{padding-left:14px}
  #stage main > aside.col:last-child{padding-right:14px}
  #stage main > aside.col .card{
    background:linear-gradient(165deg,rgba(30,23,13,.72),rgba(10,7,4,.84));
    backdrop-filter:blur(14px) saturate(1.15);box-shadow:0 10px 30px rgba(0,0,0,.35)}
  #stage main > section.center{justify-content:flex-end;gap:0;padding:0 14px 10px}
  #stage main .viewport{position:absolute;inset:0;z-index:0;border:0;border-radius:0;clip-path:none;box-shadow:none;background:#0F0B07}
  #stage main .viewport #live{object-fit:cover}
  #stage main .camrow{display:none}
  #stage main .viewport .vidtag{left:376px;top:20px;bottom:auto}
  #stage main .viewport .vidnote{left:376px;bottom:118px}
  #stage main .viewport .rec{right:360px;top:20px}
  #stage main .viewport .tcode{right:360px;bottom:118px}
  #stage main .viewport .brk.tl,#stage main .viewport .brk.bl{left:372px}
  #stage main .viewport .brk.tr,#stage main .viewport .brk.br{right:356px}
  #stage main .stepper{position:relative;z-index:2;background:rgba(11,8,5,.72);backdrop-filter:blur(12px);
    border:1px solid rgba(227,192,120,.16);padding:8px 16px 0;height:90px;box-sizing:border-box}
</style>"""
    gold = gold.replace("</style>", gold_override, 1)
    if 'name="dsh-design"' not in gold:
        gold = gold.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<meta name="dsh-design" content="bigscreen 1920x1080">', 1)
    gold = gold.replace("<title>智能取样制样送样系统 · 指挥大屏 v2</title>",
                        "<title>智能取样制样送样系统 · 指挥大屏 · 黑金典藏版</title>")
    (ROOT / "mockups" / "main-screen-v3-gold.html").write_text(gold, encoding="utf-8")

    # ================= 版本 B：宝武白（浅色） =================
    light_reps = [
        ("#22D3EE", "#0B4EA2"),
        ("#0E7490", "#0A3A78"),
        ("#FF6A00", "#C23A1F"),
        ("#F5A524", "#B45309"),
        ("rgba(34,211,238,", "rgba(11,78,162,"),
        ("rgba(255,106,0,", "rgba(194,58,31,"),
        ("rgba(255,255,255,", "rgba(15,45,90,"),
        ("rgba(14,22,32,", "rgba(255,255,255,"),
        ("rgba(6,10,16,", "rgba(238,243,248,"),
        ("rgba(5,8,13,", "rgba(244,248,252,"),
        ("rgba(8,14,22,", "rgba(255,255,255,"),
        ("#04060A", "#EEF3F8"),
        ("#060A10", "#F0F5FA"),
        ("#080D14", "#FFFFFF"),
        ("#E9EFF7", "#0F2440"),
        ("#8695A8", "#4E6178"),
        ("#546274", "#56687D"),
        # WebGL 着色 ramp（青→宝武蓝）
        ("vec3 cy = vec3((8.0+232.0*f*f*f)/255.0, (56.0+194.0*f)/255.0, (74.0+181.0*f)/255.0);",
         "vec3 cy = vec3((12.0+58.0*f)/255.0, (44.0+106.0*f)/255.0, (96.0+140.0*f)/255.0);"),
        ("vec3 orr = vec3((150.0+105.0*f)/255.0, (58.0+110.0*f)/255.0, (4.0+40.0*f)/255.0);",
         "vec3 orr = vec3((150.0+90.0*f)/255.0, (46.0+84.0*f)/255.0, (20.0+40.0*f)/255.0);"),
        ("Math.round(8+232*f*f*f)", "Math.round(12+58*f)"),
        ("Math.round(56+194*f)", "Math.round(44+106*f)"),
        ("Math.round(74+181*f)", "Math.round(96+140*f)"),
        ("Math.round(150+105*f)", "Math.round(150+90*f)"),
        ("Math.round(58+110*f)", "Math.round(46+84*f)"),
        ("Math.round(4+40*f)", "Math.round(20+40*f)"),
    ]
    tmp = base[:m0] + "@@MOCK@@@" + base[m1:]
    light = apply_reps(tmp, light_reps)
    light = light.replace("@@MOCK@@@", mock_block)
    light_override = """  /* ============ 主题：宝武白（浅色汇报版） ============ */
  html,body{background:#DDE6F0}
  #bgc{display:none}
  #stage::after{display:none}
  #stage::before{
    opacity:.9;
    background-image:linear-gradient(rgba(11,78,162,.05) 1px, transparent 1px),
                     linear-gradient(90deg, rgba(11,78,162,.05) 1px, transparent 1px);
    background-size:44px 44px;
  }
  .grain{display:none}
  header{background:linear-gradient(180deg,rgba(255,255,255,.96),rgba(255,255,255,.55) 78%,transparent)}
  .frame i{border-color:rgba(11,78,162,.35)}
  .card{background:#fff;clip-path:none;border-radius:8px;border-color:rgba(11,78,162,.14);
    box-shadow:0 10px 26px rgba(15,45,90,.07)}
  .card::before,.card::after{display:none}
  .cam{clip-path:none;border-radius:6px;background:linear-gradient(150deg,#fff,#F3F8FC);border-color:rgba(11,78,162,.14)}
  .cam .lx{display:none}
  .pill{clip-path:none;border-radius:999px;background:#fff;border-color:rgba(11,78,162,.22)}
  .logos img{filter:none}
  .ch .sq{box-shadow:none}
  .viewport{clip-path:none;border-radius:8px;border-color:rgba(11,78,162,.22);background:#F1F6FB;
    box-shadow:0 10px 26px rgba(15,45,90,.10), inset 0 0 0 1px rgba(255,255,255,.6)}
  .stepper .st-line{background:rgba(15,45,90,.12)}
  .st .n{background:#fff;border-color:rgba(15,45,90,.2);font-weight:600}
  .st.done .n{box-shadow:none}
  .st.now .n{box-shadow:0 0 0 4px rgba(194,58,31,.15)}
  .stepper .st.now .l{color:#B93A24;font-weight:700}
  .cam.on .nm{color:var(--text)}
  .stepper .st.now .l{color:#B93A24}
  footer{background:linear-gradient(0deg,rgba(255,255,255,.96),rgba(255,255,255,.55));border-top:1px solid rgba(11,78,162,.14)}
  /* 视频区改浅色：无信号时的合成场景与卡片同色系，不突兀 */
  .viewport .vid{background:
    radial-gradient(48% 40% at 52% 104%, rgba(194,58,31,.10), transparent 70%),
    radial-gradient(70% 60% at 20% 20%, rgba(11,78,162,.10), transparent 66%),
    linear-gradient(180deg,#F8FBFF 0%,#EEF4FA 62%,#E4ECF6 100%)}
  .viewport .struct{background:linear-gradient(180deg,rgba(11,78,162,.02),rgba(11,78,162,.14));filter:blur(1px)}
  .viewport .steam{background:radial-gradient(closest-side,rgba(194,58,31,.12),transparent)}
  .viewport .rshadow{background:radial-gradient(closest-side,rgba(15,45,90,.20),rgba(15,45,90,0))}
  .viewport .mock svg [stroke="#22D3EE"]{stroke:#0B4EA2}
  .viewport .mock svg [fill="rgba(34,211,238,.05)"]{fill:rgba(11,78,162,.06)}
  .viewport .mock svg [fill="rgba(34,211,238,.03)"]{fill:rgba(11,78,162,.04)}
  .viewport .mock svg [fill="#060A10"]{fill:#E8F0F8}
  .viewport .mock svg [stroke="#FF6A00"]{stroke:#C23A1F}
  .viewport .mock svg [fill="rgba(255,106,0,.16)"]{fill:rgba(194,58,31,.14)}
  .viewport .mock svg [fill="rgba(255,106,0,.12)"]{fill:rgba(194,58,31,.12)}
  .viewport .mock svg circle[fill="#FF6A00"]{fill:#C23A1F}
  .viewport .vidtag{color:#0B4EA2;text-shadow:none}
  .viewport .vidtag .bar{background:#0B4EA2;box-shadow:none}
  .viewport .rec span{color:#0B4EA2 !important}
  .viewport .tcode{color:#56687D}
  .viewport .tcode b{color:#0F2440}
  .viewport .vidnote{color:#2E4258}
  .viewport .vidnote b{color:#C23A1F;text-shadow:none}
  .viewport .brk{border-color:rgba(11,78,162,.35)}
  /* 实拍画面本身是深色的，开播时叠字换回浅色半透明底 */
  .viewport.live::before{background:linear-gradient(180deg,rgba(4,9,18,.85),rgba(4,9,18,0))}
  .viewport.live .vidtag{color:#BFE9FF;text-shadow:0 0 12px rgba(0,120,255,.5);border-color:rgba(170,225,255,.28)}
  .viewport.live .vidtag .bar{background:#7FD7FF;box-shadow:0 0 10px #7FD7FF}
  .viewport.live .rec span{color:#BFE9FF !important}
  .viewport.live .tcode{color:#C7D5E4}
  .viewport.live .tcode b{color:#F2F8FF}
  .viewport.live .vidnote{color:#E3ECF7}
  .viewport.live .vidnote b{color:#FF9A6A}
  .viewport.live .brk{border-color:rgba(170,225,255,.6)}

  /* ===== 结构：汇报看板（顶部 KPI 带 + 主区视频/孪生双栏 + 底部数据带 + 步骤条） ===== */
  #stage main{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));
    grid-template-rows:auto minmax(0,1fr) auto 84px;gap:12px 14px}
  #stage main > aside.col,#stage main > section.center{display:contents}
  #stage main .card.mission{grid-column:1 / span 3;grid-row:1}
  #stage main .card:has(.gauges){grid-column:4 / span 3;grid-row:1}
  #stage main .card:has(.safe){grid-column:7 / span 2;grid-row:1}
  #stage main .card:has(.stat){grid-column:9 / span 4;grid-row:1}
  #stage main .viewport{grid-column:1 / span 4;grid-row:2}
  #stage main .viewport.vp2{grid-column:5 / span 4;grid-row:2}
  #stage main .card.twinbox{grid-column:9 / span 4;grid-row:2}
  #live2{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;z-index:1;display:none;background:#000}
  #vp2.live #live2{display:block}
  #vp2 .mock{display:none}
  #vp2:not(.live) .rec,#vp2:not(.live) .tcode{display:none}
  #stage main .card.curves{grid-column:1 / span 4;grid-row:3}
  #stage main .card:has(.joints){grid-column:5 / span 4;grid-row:3}
  #stage main .card:has(.pose){grid-column:9 / span 2;grid-row:3}
  #stage main .camrow{grid-column:11 / span 2;grid-row:3;display:flex;flex-direction:column;gap:6px}
  #stage main .camrow .cam{height:auto;flex:1 1 0;min-height:0;padding:5px 10px}
  #stage main .stepper{grid-column:1 / span 12;grid-row:4;height:84px;padding:2px 4px 0}
</style>"""
    light = light.replace("</style>", light_override, 1)
    if 'name="dsh-design"' not in light:
        light = light.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<meta name="dsh-design" content="bigscreen 1920x1080">', 1)
    light = light.replace("<title>智能取样制样送样系统 · 指挥大屏 v2</title>",
                          "<title>智能取样制样送样系统 · 指挥大屏 · 宝武白</title>")
    vp2_html = '''      <div class="viewport vp2" id="vp2">
        <div class="mock" aria-hidden="true"></div>
        <video id="live2" muted autoplay playsinline loop></video>
        <div class="brk tl"></div><div class="brk tr"></div><div class="brk bl"></div><div class="brk br"></div>
        <div class="vidtag"><span class="bar"></span><span id="vidtag2-t">CAM-02 · 外部全景</span></div>
        <div class="rec"><span class="rd"></span><span style="color:#22D3EE">LIVE</span></div>
        <div class="tcode">TC <b id="tc2">00:00:00:00</b></div>
      </div>
'''
    light = light.replace('      <div class="camrow">', vp2_html + '      <div class="camrow">', 1)
    vp2_script = '''<script>
(function(){
  var qs = new URLSearchParams(location.search);
  var src = qs.get('video2') || qs.get('video');
  var v2 = document.getElementById('live2'), vp2 = document.getElementById('vp2');
  if(!v2 || !vp2 || !src) return;
  v2.muted = true; v2.loop = true; v2.src = src;
  function on(){
    vp2.classList.add('live');
    var cams = document.querySelectorAll('.camrow .cam');
    if(cams[1]){ cams[1].classList.remove('warn'); cams[1].classList.add('on'); var s = cams[1].querySelector('.st'); if(s) s.textContent = 'ON AIR'; }
  }
  v2.addEventListener('loadedmetadata', function(){
    var e = document.getElementById('vidtag2-t');
    if(e) e.textContent = 'CAM-02 · 外部全景 · ' + v2.videoWidth + '×' + v2.videoHeight + ' · 本地视频';
  });
  v2.addEventListener('loadeddata', function(){
    try { v2.currentTime = Math.min(55, (v2.duration || 120) / 3); } catch(e){}
    var pr = v2.play(); if(pr && pr.then) pr.then(on, on); else on();
  });
  v2.addEventListener('playing', on);
  v2.addEventListener('error', function(){ vp2.classList.remove('live'); });
  setInterval(function(){
    var e = document.getElementById('tc2'); if(!e) return;
    var d = new Date(), p = function(n){ return ('0' + n).slice(-2); };
    e.textContent = p(d.getHours()) + ':' + p(d.getMinutes()) + ':' + p(d.getSeconds()) + ':' + p(Math.floor(Date.now() / 40) % 25);
  }, 100);
})();
</script>
'''
    light = light.replace('</body>', vp2_script + '</body>', 1)
    (ROOT / "mockups" / "main-screen-v3-light.html").write_text(light, encoding="utf-8")
    print("ok", len(gold), len(light))


if __name__ == "__main__":
    main()

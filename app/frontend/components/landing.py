from base64 import b64encode
from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).resolve().parents[1] / "assets"


def landing():
    art = b64encode((ASSETS / "hero.svg").read_bytes()).decode("ascii")
    st.html(f"""
    <nav class="ss-nav">
      <a class="ss-brand" href="/" target="_self"><span class="ss-mark">S</span> StudySubmit</a>
      <div class="ss-links"><a href="#" target="_self">Басты бет</a><a href="#features" target="_self">Мүмкіндіктер</a>
      <a href="#about" target="_self">Жүйе туралы</a><a href="?view=login" target="_self">Кіру</a>
      <a class="ss-register" href="?view=register" target="_self">Тіркелу</a></div>
    </nav>
    <section class="ss-hero">
      <div class="ss-copy"><p class="ss-kicker">Университеттің цифрлық оқу кеңістігі</p>
      <h1>Білім.<br>Технология.<br><span>Жаңа мүмкіндіктер.</span></h1>
      <p>Тапсырмаларды басқарудың, білімді бағалаудың және цифрлық оқытудың жаңа деңгейі.</p>
      <div class="ss-actions"><a class="ss-cta" href="?view=register" target="_self">Жұмысты бастау ↗</a>
      <a href="#features" target="_self">Жүйемен танысу ↓</a></div></div>
      <div class="ss-art-zone"><img class="ss-art" alt="Цифрлық тапсырмалар композициясы" src="data:image/svg+xml;base64,{art}"></div>
    </section>
    <h2 id="features">Оқу мен бағалауға арналған құралдар</h2>
    <div class="ss-bento">
      <article class="ss-card"><span class="ss-icon ss-icon-document" aria-hidden="true"></span><h3>Тапсырмалар</h3><p>Жұмысты, бағалау талаптарын және мерзімдерді бір жерден қараңыз.</p></article>
      <article class="ss-card"><span class="ss-icon ss-icon-trend" aria-hidden="true"></span><h3>Үлгерім</h3><p>Бағалардың өзгерісін бақылаңыз және оқытушы пікіріне оралыңыз.</p></article>
      <article class="ss-card"><span class="ss-icon ss-icon-shield" aria-hidden="true"></span><h3>Қауіпсіз тапсыру</h3><p>Жұмысты жүйеге жүктеңіз. Файл тиісті қатысушыларға ғана қолжетімді.</p></article>
    </div>
    <h2 id="about">StudySubmit туралы</h2>
    <p>Студенттер тапсырма орындайды, оқытушылар жұмыс тексереді, әкімшілер оқу кеңістігін басқарады.</p>
    <script>
      const zone = document.querySelector(".ss-art-zone");
      if (zone && !zone.dataset.pointerReady && !matchMedia("(prefers-reduced-motion: reduce)").matches) {{
        const art = zone.querySelector(".ss-art");
        zone.dataset.pointerReady = "true";
        zone.addEventListener("pointermove", (event) => {{
          const bounds = zone.getBoundingClientRect();
          const horizontal = (event.clientX - bounds.left) / bounds.width - 0.5;
          const vertical = (event.clientY - bounds.top) / bounds.height - 0.5;
          art.style.transform = `perspective(850px) rotateY(${{horizontal * 23}}deg) rotateX(${{-vertical * 17}}deg) scale(1.04)`;
        }});
        zone.addEventListener("pointerleave", () => {{ art.style.transform = ""; }});
      }}
    </script>
    """, unsafe_allow_javascript=True)

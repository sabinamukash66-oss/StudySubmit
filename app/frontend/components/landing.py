from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).resolve().parents[1] / "assets"


def landing():
    art = (ASSETS / "hero.svg").read_text().replace("<svg ", '<svg class="ss-art" role="img" aria-label="Цифрлық тапсырмалар композициясы" ', 1)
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
      <div class="ss-art-zone">{art}</div>
    </section>
    <h2 id="features">Оқу мен бағалауға арналған құралдар</h2>
    <div class="ss-bento">
      <article class="ss-card"><svg viewBox="0 0 24 24"><rect x="4" y="3" width="16" height="18" rx="3"/><path d="M8 8h8m-8 4h8m-8 4h5"/></svg><h3>Тапсырмалар</h3><p>Жұмысты, бағалау талаптарын және мерзімдерді бір жерден қараңыз.</p></article>
      <article class="ss-card"><svg viewBox="0 0 24 24"><path d="M4 18l5-5 4 2 7-9M15 6h5v5"/></svg><h3>Үлгерім</h3><p>Бағалардың өзгерісін бақылаңыз және оқытушы пікіріне оралыңыз.</p></article>
      <article class="ss-card"><svg viewBox="0 0 24 24"><path d="m12 3 8 3v6c0 5-8 9-8 9s-8-4-8-9V6zm-4 8 3 3 5-5"/></svg><h3>Қауіпсіз тапсыру</h3><p>Жұмысты жүйеге жүктеңіз. Файл тиісті қатысушыларға ғана қолжетімді.</p></article>
    </div>
    <h2 id="about">StudySubmit туралы</h2>
    <p>Студенттер тапсырма орындайды, оқытушылар жұмыс тексереді, әкімшілер оқу кеңістігін басқарады.</p>
    """)

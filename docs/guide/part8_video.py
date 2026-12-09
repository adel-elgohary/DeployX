from common import table, callout, diagram, code

HTML = r"""
<section class="chapter" id="ch8-video">
  <div class="chapter-band">
    <span class="chapter-kicker">CHAPTER 08</span>
    <span class="chapter-num">08</span>
    <h1>بناء فيديو الديمو</h1>
    <p class="chapter-sub">لقطات حقيقية + تعليق مصري + شرائح مصمّمة، كلها مُولّدة بكود واحد</p>
  </div>

  <p>
    الفيديو ليس تسجيلًا يدويًا؛ هو <b>برنامج</b> يبني نفسه:
    <code class="inline">demo/build_video.py</code> يقرأ لقطات الشاشة الحقيقية،
    يولّد التعليق الصوتي العربي، يرسم شرائح بالـ Pillow، يحرّك الصور (Ken Burns)،
    يضيف ترجمة متزامنة، ثم يجمع كل شيء بـ ffmpeg في MP4 واحد. أي تغيير في
    الأرقام أو النصوص يعيد إنتاج الفيديو بالكامل بأمر واحد.
  </p>

  <h2><span class="num">8.1</span>المخرجات</h2>
  """ + table(
    ["البند", "القيمة"],
    [
        ["الملف", "<code class='inline'>demo/DeployX-Demo.mp4</code>"],
        ["المدة", "2:54"],
        ["الدقة", "1920×1080"],
        ["الإطارات", "25 fps"],
        ["الصوت", "AAC 192kbps — تعليق <code class='inline'>ar-EG-ShakirNeural</code>"],
        ["العناصر", "12 مشهدًا: 6 لقطات حقيقية + 6 شرائح مصمّمة"],
        ["الحالة", "<span class='badge warn'>untracked</span> (لم يُضف إلى Git بعد)"],
    ],
    widths=["28%", "72%"],
  ) + r"""

  <h2><span class="num">8.2</span>الاعتماديات</h2>
  """ + table(
    ["الحزمة", "الدور"],
    [
        ["arabic_reshaper + python-bidi", "تشكيل الحروف العربية وإعادة ترتيب الاتجاه (RTL) قبل الرسم بـ Pillow."],
        ["edge_tts", "توليد الصوت من نص عربي بصوت <code class='inline'>ar-EG-ShakirNeural</code> (Microsoft Edge TTS)."],
        ["Pillow (PIL)", "رسم الشرائح، النصوص، الأشرطة، التدرجات، والصور."],
        ["numpy", "معالجة الصوت PCM (تجميع/حشو)."],
        ["imageio-ffmpeg", "يوفر ffmpeg محمولًا دون تثبيت نظامي."],
        ["mutagen", "قراءة مدة ملف MP3 لضبط توقيت المشاهد."],
    ],
    widths=["30%", "70%"],
  ) + r"""

  <h2><span class="num">8.3</span>الإعدادات والمشاهد</h2>
  """ + code("demo/build_video.py", ranges=[(1, 55)], title="build_video.py — الاستيراد والثوابت") + r"""
  <p>
    الثوابت تحدد كل شيء: الأبعاد، معدل الإطارات، العينة الصوتية، الصوت المستخدم،
    وألوان التصميم (خلفية داكنة، أزرق، أخضر مائي) — نفس هوية غلاف الدليل.
  </p>
  """ + code("demo/build_video.py", ranges=[(56, 102)], title="build_video.py — قائمة SCENES") + r"""
  <p>
    كل عنصر في <code class="inline">SCENES</code> هو dict فيه:
  </p>
  """ + table(
    ["المفتاح", "المعنى"],
    [
        ["id", "اسم المشهد (ويُستخدم لاسم ملف الصوت <code class='inline'>audio/&lt;id&gt;.mp3</code>)."],
        ["kind", "<code class='inline'>slide</code> (شريحة مرسومة) أو <code class='inline'>image</code> (لقطة حقيقية)."],
        ["slide / image", "اسم دالة الشريحة أو اسم ملف اللقطة في <code class='inline'>assets/shots/</code>."],
        ["kicker / title", "السطر الصغير والعنوان الكبير في الهيدر."],
        ["narration", "النص العربي الذي يُحوَّل إلى صوت وترجمة."],
        ["min_dur", "أقل مدة للمشهد حتى لو انتهى الصوت."],
    ],
    widths=["24%", "76%"],
  ) + r"""
  <p>
    تسلسل المشاهد يحكي قصة: نظرة عامة → التطبيق → البنية التحتية → CI/CD →
    الجودة → المراقبة → التنبيهات → الختام. هذا مهم للعرض: لا تقفز بين
    الأدوات عشوائيًا.
  </p>

  <h2><span class="num">8.4</span>اللغة العربية في الصور</h2>
  <p>
    Pillow لا يشكّل العربية تلقائيًا. بدون معالجة، الحروف تظهر منفصلة وبترتيب
    معكوس (مثال: «مشروع» تصبح «ع و ر ش م»). الحل دالتان:
  </p>
  """ + code("demo/build_video.py", ranges=[(47, 54)], title="build_video.py — ar()") + r"""
  <p>
    <code class="inline">arabic_reshaper.reshape()</code> يربط الحروف (contextual
    forms)، ثم <code class="inline">get_display()</code> يعكس ترتيب المقاطع
    ليظهر النص صحيحًا في محرك رسم يعتمد LTR. كل نص عربي يمر عبر
    <code class="inline">ar()</code> قبل <code class="inline">draw.text</code>.
  </p>
  <p>
    ولأن الأسطر تحتاج لفًا (wrapping) حسب عرض البكسل، هناك
    <code class="inline">wrap_rtl</code> يقيس بـ <code class="inline">getlength(ar(...))</code>
    ويضيف كلمة كلمة، ثم <code class="inline">draw_rtl</code> يحاذي لليمين.
  </p>

  <h2><span class="num">8.5</span>من شريحة إلى إطار</h2>
  """ + code("demo/build_video.py", ranges=[(205, 236)], title="build_video.py — slide_intro()") + r"""
  <p>
    كل شريحة دالة ترجع صورة 1920×1080. العناصر المتكررة:
  </p>
  <ul>
    <li><b>gradient_bg()</b>: خلفية بتوهجات دائرية وشبكة خفيفة (grid).</li>
    <li><b>rounded()</b>: مستطيلات بزوايا دائرية للبطاقات.</li>
    <li><b>pill()</b>: أقراص للأدوات (Terraform, EKS, …).</li>
    <li><b>header()</b>: شريط علوي شبه شفاف + شعار + عنوان عربي (يُضاف فوق اللقطات الحقيقية أيضًا ليبقى النص مقروءًا).</li>
    <li><b>footer()</b>: شريط تقدّم + رقم المشهد + رابط GitHub.</li>
  </ul>

  <h2><span class="num">8.6</span>الصوت: TTS والقياس</h2>
  """ + code("demo/build_video.py", ranges=[(445, 465)], title="build_video.py — TTS + تحويل MP3 إلى PCM") + r"""
  <ul>
    <li><b>gen_tts</b>: يولّد MP3 لكل مشهد مرة واحدة (cache). لو الملف موجود وأكبر من 1KB يتخطاه — إعادة التشغيل سريعة.</li>
    <li><b>edge_tts.Communicate(narration, VOICE, rate="+4%")</b>: صوت مصري طبيعي بسرعة +4% لتناسب مدة الفيديو.</li>
    <li><b>audio_duration</b>: يقرأ مدة MP3 عبر mutagen — أساس حساب مدة المشهد.</li>
    <li><b>mp3_to_pcm</b>: يحوّل إلى PCM ثنائي القناة 44.1kHz عبر ffmpeg، ليُدمج مع المسارات الأخرى.</li>
  </ul>

  <h2><span class="num">8.7</span>الرندر: من إطارات إلى فيديو</h2>
  """ + code("demo/build_video.py", ranges=[(468, 582)], title="build_video.py — cover_resize / render") + r"""
  <p>
    هذا هو قلب المونتاج:
  </p>
  <ol>
    <li><b>timelines</b>: لكل مشهد مدة = max(min_dur, lead + narration + tail).</li>
    <li><b>split_chunks</b>: يقسّم النص إلى جمل قصيرة (≤95 حرفًا) عند علامات الترقيم، لتظهر الترجمة جملة جملة.</li>
    <li><b>subtitle_strip</b>: يرسم شريطًا داكنًا متدرجًا مع النص العربي أسفل الإطار.</li>
    <li><b>cover_resize(zoom)</b>: للقطات الحقيقية، تكبير تدريجي من 1.02 إلى 1.08 (Ken Burns) لتبدو حيّة.</li>
    <li><b>fade in/out</b>: 0.35 ثانية تلاشي في بداية ونهاية كل مشهد.</li>
    <li><b>footer progress</b>: شريط تقدم عالمي يتحرك عبر الفيديو كله.</li>
    <li><b>ffmpeg stdin</b>: الإطارات تُكتب خامًا (rgb24) إلى pipe، وlibx264 يضغطها بجودة CRF 20.</li>
  </ol>

  <h2><span class="num">8.8</span>تجميع الصوت والمزج</h2>
  """ + code("demo/build_video.py", ranges=[(584, 611)], title="build_video.py — build_audio + mux") + r"""
  <p>
    <code class="inline">build_audio</code> يبني موجة واحدة: لكل مشهد صمت
    <code class="inline">lead</code> ثم الكلام ثم صمت <code class="inline">tail</code>.
    ثم يضبط الطول الكلي ليطابق الفيديو بالضبط (حشو أو قص). النتيجة WAV.
    <code class="inline">mux</code> يدمج الفيديو والصوت مع
    <code class="inline">-shortest</code> وAAC 192k.
  </p>

  <h2><span class="num">8.9</span>الدالة الرئيسية</h2>
  """ + code("demo/build_video.py", ranges=[(613, 668)], title="build_video.py — main()") + r"""
  <p>
    أوضاع التشغيل: <code class="inline">python build_video.py tts</code> يولد
    الصوت فقط (مفيد لتصحيح النطق)، و<code class="inline">all</code> يبني كل شيء.
  </p>

  <h2><span class="num">8.10</span>سير العمل الكامل</h2>
  """ + diagram(r"""
capture screenshots (real browser, Playwright)
        |
        v
demo/assets/shots/*.png
        |
        +--> build_slide() for designed scenes (Pillow)
        |
        v
gen_tts() -> assets/audio/<id>.mp3  (edge-tts, ar-EG-ShakirNeural)
        |
        v
timelines: duration, chunks, pcm
        |
        v
render(): frames -> ffmpeg (libx264, no audio)
        |
        v
build_audio(): concat PCM + silence -> narration.wav
        |
        v
mux(): video + wav -> DeployX-Demo.mp4 (AAC)
""", "خط إنتاج الفيديو") + r"""

  <h2><span class="num">8.11</span>لماذا فيديو مُولّد وليس تسجيلًا يدويًا؟</h2>
  """ + table(
    ["المعيار", "تسجيل يدوي", "مُولّد بالكود (المختار)"],
    [
        ["التحديث", "إعادة تصوير كل شيء يدويًا", "أمر واحد يعيد البناء"],
        ["الاتساق", "الخط والألوان يختلفان", "نفس الهوية في كل مشهد"],
        ["الدقة", "يعتمد على مهارة المونتاج", "محددة بكود وقابلة للمراجعة"],
        ["الحجم", "ملف ثقيل غالبًا", "H.264 CRF 20 متوازن"],
        ["الأسرار", "قد تظهر بالخطأ في لقطة", "يمكن إخفاؤها من المصدر"],
    ],
    widths=["22%", "39%", "39%"],
  ) + r"""

  <div class="callout note">
    <div class="callout-title">ℹ️ ملاحظة على الأرقام</div>
    <div class="callout-body">
      لقطات Jenkins في الفيديو تعرض Build #13، بينما آخر بناء موثّق في الدليل
      هو #14. السبب أن الفيديو صُوّر قبل دمج SonarQube النهائي. كل الأرقام في
      الفصل ١٢ محدّثة إلى #14.
    </div>
  </div>
</section>
"""

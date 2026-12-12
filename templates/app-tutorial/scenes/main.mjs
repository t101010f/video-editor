export default { role: 'supervisor', title: ['نظام انتظار العيادات', 'شرح الواجهة الرئيسية'], steps: [
  { say: 'هلا والله، هذا شرح سريع للواجهة الرئيسية في نظام انتظار العيادات.', act: async h => {} },
  { say: 'أيقونة الشخص للدخول، تكتب اسم المستخدم وكلمة المرور وتضغط دخول.', act: async h => {
      await h.ring('#loginBtn'); await h.sleep(700); await h.unring(); await h.tap('#loginBtn'); await h.sleep(500);
      await h.type('#loginUsername', 'manager'); await h.type('#loginPassword', '123456'); await h.sleep(300);
      await h.tap('#loginModal .btn-primary', { click: false }); await h.login(); } },
  { say: 'بعد ما تدخل، تطلع لك كروت العيادات اللي مسندة لحسابك بس.', act: async h => { await h.show('#clinicsGrid'); } },
  { say: 'في كل كرت تشوف اسم العيادة بالعربي والإنجليزي.', act: async h => { await h.ring('.clinic-card .name'); await h.sleep(900); await h.ring('.clinic-card .name-en'); } },
  { say: 'والرقم الكبير هو الرقم الحالي اللي طالع على شاشات الانتظار.', act: async h => { await h.ring('.clinic-card .number-row'); } },
  { say: 'الزر الأزرق، الزائد، ينادي الرقم اللي بعده، ويطلع النداء في صالة الانتظار.', act: async h => {
      await h.ring('.clinic-card .inc'); await h.sleep(600); await h.tap('.clinic-card .inc'); await h.sleep(900); await h.tap('.clinic-card .inc'); } },
  { say: 'الزر البرتقالي يرجّع الرقم خطوة لورا، لو ضغطت بالغلط.', act: async h => {
      await h.ring('.clinic-card .dec'); await h.sleep(700); await h.tap('.clinic-card .dec'); } },
  { say: 'والزر الأحمر يصفّر رقم العيادة، بعد ما تأكد.', act: async h => {
      await h.ring('.clinic-card .rst'); await h.sleep(600); await h.tap('.clinic-card .rst', { click: false }); await h.unring();
      await h.fakeConfirm('هل تريد تصفير رقم عيادة الباطنية؟'); await h.page.locator('.clinic-card .rst').first().click(); } },
  { say: 'زر لوحة الإدارة يفتح لك التبويبات المسموحة لحسابك.', act: async h => { await h.ring('#adminBtn'); } },
  { say: 'وهذي الأيقونة للخروج من حسابك.', act: async h => { await h.ring('#logoutBtn'); } },
  { say: 'أيقونة القمر تبدّل بين الوضع الفاتح والوضع الغامق.', act: async h => {
      await h.ring('#themeToggle'); await h.sleep(500); await h.tap('#themeToggle'); await h.sleep(1300); await h.tap('#themeToggle'); } },
  { say: 'أيقونة السماعة تشغّل صوت النداء أو توقفه في هالجهاز.', act: async h => { await h.ring('#ttsToggle'); } },
  { say: 'وأيقونة الهلال تشغّل صوت الأذان أو توقفه في هالجهاز.', act: async h => { await h.ring('#adhanToggle'); } },
  { say: 'أيقونة الأسهم تكبّر الصفحة على كامل الشاشة.', act: async h => { await h.ring('#fsBtn'); } },
  { say: 'إشارة الواي فاي توضّح حالة الاتصال، إذا خضرا يعني متصل.', act: async h => { await h.ring('#connIcon'); } },
  { say: 'وأيقونة الحقوق تعرض معلومات البرنامج.', act: async h => { await h.ring('#aboutBtn'); } },
  { say: 'وجنب العيادات تطلع الإعلانات والمواد التوعوية.', act: async h => { await h.ring('#adsPanel'); await h.sleep(1300); await h.ring('#awarenessPanel'); }, top: true },
  { say: 'وتحت، شريط الإرشادات، مع التاريخ والوقت.', act: async h => { await h.ring('#ticker'); }, top: true },
  { say: 'وبس، هذا شرح الواجهة الرئيسية.', act: async h => { await h.unring(); } }
] };

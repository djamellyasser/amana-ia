# coding: utf-8
import random,re,json,datetime
from pathlib import Path
from collections import Counter
root=Path(__file__).resolve().parents[2]
(root/'data').mkdir(exist_ok=True)
r=random.Random(20261214)
langs='fr ar dz arabizi mixed'.split()
types='loan complaint transfer opening email statement support card'.split()
labels='PERSON AGE DATE_OF_BIRTH ADDRESS LOCATION PROFESSION PHONE EMAIL NIN NIF CCP RIP RIB CARD_NUMBER SALARY LOAN_AMOUNT BALANCE TRANSACTION_AMOUNT'.split()
# Each row: train / dev / test
intents="""Je voudrais financer un logement|Puis-je simuler un crédit auto|Comment obtenir un prêt pour des travaux
Je conteste des frais en double|Le distributeur a débité le compte sans donner de billets|Je souhaite signaler un prélèvement injustifié
Je veux effectuer un virement|Comment ajouter un bénéficiaire au virement|Peut-on annuler le transfert en attente
Je souhaite ouvrir un compte courant|Quels justificatifs pour un premier compte|Est-ce possible de créer un compte épargne en ligne
Merci de répondre à mon courriel concernant le dossier|Je vous écris pour confirmer la réception des pièces jointes|Par retour de mail, pouvez-vous préciser où en est le dossier
Je voudrais le relevé du mois dernier|Comment télécharger un extrait de compte|Il me faut un duplicata du relevé annuel
Je ne peux plus accéder à mon espace client|Comment réinitialiser mon accès mobile|L’application reste bloquée à la connexion
Je demande une nouvelle carte|Ma carte expire bientôt, comment la renouveler|Où retirer ma carte de paiement
أريد تمويل شراء مسكن|كيف أحسب أقساط قرض السيارة|ما شروط الحصول على قرض للترميم
أعترض على اقتطاع الرسوم مرتين|خُصم المبلغ دون استلام النقود من الموزع|أريد الإبلاغ عن خصم غير مبرر
أرغب في تحويل مبلغ إلى حساب آخر|كيف أضيف مستفيدا للحوالة|هل يمكن إلغاء التحويل المعلق
أرغب في فتح حساب جار|ما الوثائق اللازمة لأول حساب|هل يمكن فتح حساب توفير عن بعد
أرجو الرد على رسالتي الإلكترونية بخصوص الملف|أراسلكم لتأكيد استلام المرفقات|هل يمكن إرسال حالة الملف عبر البريد الإلكتروني
أريد كشف الحساب للشهر الماضي|كيف أحمل مستخرج الحساب|أحتاج نسخة ثانية من الكشف السنوي
تعذر الدخول إلى فضاء الزبون|كيف أعيد تفعيل الدخول عبر الهاتف|يتوقف التطبيق عند تسجيل الدخول
أطلب إصدار بطاقة جديدة|كيف أجدد بطاقتي قبل انتهاء صلاحيتها|أين أستلم بطاقة الدفع
حبيت ندير كريدي باش نشري دار|كيفاش نحسب قسط كريدي الطوموبيل|واش لازم باش نسلف للترميم
نحيتولي المصاريف زوج مرات|الموزع نقّصلي من الحساب وما عطانيش الدراهم|حاب نفهم علاش قطعتولي بلا سبب
حبيت نبعث دراهم لحساب آخر|كيفاش نزيد واحد باش نحولو الدراهم|نقدر نحبس التحويل قبل ما يفوت
بغيت نفتح كونت جاري|واش نجيب باش نفتح أول حساب|نقدر نفتح حساب توفير من الدار
جاوبوني على المايل تاع الدوسي|بعثتلكم المايل، وصلوكم الوراق|تقدرو تبعثولي وين راه الدوسي بالمايل
حبيت الريلوفي تاع الشهر لي فات|كيفاش نحمّل كشف الحساب|خاصني نسخة أخرى من الريلوفي تاع العام
ما قدرتش ندخل للحساب تاعي|كيفاش نعاود نفعّل الدخول من التيليفون|التطبيق يحبس كي ندخل
حبيت نطلب كارطة جديدة|الكارطة قربت تخلص كيفاش نجددها|منين ندي الكارطة تاعي
7abit ndir crédit bach nechri dar|Kifach ne7seb mensualité ta3 tomobil|Wach lazm bach nselef lel travaux
Na7itouli les frais zouj merat|DAB na9asli w ma 3tanich drahem|3lach 9ta3touli bla sabab
7abit neb3at drahem l compte akhor|Kifach nzid bénéficiaire bach n7awel|Ne9der n7ebes virement mazal ma dazch
Bghit nefta7 compte courant|Wach njib bach nefta7 awal compte|Ne9der nefta7 compte épargne men dar
Jawbouni 3la mail ta3 dossier|B3atlekoum mail, weslou les pièces|T9edrou teb3atouli état dossier par mail
7abit relevé ta3 chhar li fat|Kifach ntéléchargi extrait ta3 compte|Khasni copie okhra ta3 relevé annuel
Ma 9dertch nedkhol l compte ta3i|Kifach n3awed nactivi accès mobile|L’appli te7bes ki nconnecti
7abit netleb carte jdida|La carte 9erbet tekhlas kifach njededha|Win nedi carte ta3i
حبيت crédit باش نشري دار|كيفاش نحسب mensualité تاع السيارة|واش لازم لقرض travaux
نحيتولي les frais زوج مرات|Le distributeur نقصلي وما عطانيش الدراهم|علاش كاين prélèvement بلا سبب
حبيت ندير virement لحساب آخر|كيفاش نزيد bénéficiaire جديد|نقدر نلغي transfert en attente
حبيت نفتح compte courant|واش نجيب باش نفتح premier compte|نقدر نفتح compte épargne من الدار
جاوبوني على mail تاع الملف|بعثتلكم les pièces jointes وصلوكم|ابعثولي état du dossier بالمايل
حبيت relevé تاع الشهر لي فات|كيفاش نحمل extrait de compte|خاصني نسخة من relevé annuel
ما قدرتش ندخل espace client|كيفاش نرجع accès mobile|التطبيق يحبس في connexion
حبيت نطلب carte جديدة|كيفاش نجدد la carte قبل ما تخلص|منين ندي carte de paiement""".splitlines()
fields="""nom|âge|né(e) le|adresse|ville|profession|tél.|courriel|NIN|NIF|CCP|RIP|RIB|carte|salaire|crédit demandé|solde|montant de l’opération
الاسم|العمر|تاريخ الميلاد|العنوان|المدينة|المهنة|الهاتف|البريد الإلكتروني|رقم التعريف الوطني|الرقم الجبائي|الحساب البريدي|بيان الهوية البريدية|بيان الهوية البنكية|رقم البطاقة|الراتب|القرض المطلوب|الرصيد|مبلغ العملية
اسمي|عمري|تاريخ ميلادي|عنواني|نسكن في|خدمتي|نمرو تاعي|المايل تاعي|رقم التعريف الوطني|الرقم الجبائي|حسابي البريدي|RIP تاعي|RIB تاعي|نمرو الكارطة|نخلص فالشهر|الكريدي لي حبيت|واش عندي فالحساب|المبلغ تاع العملية
smi|3omri|date naissance|adresse ta3i|nsken f|khedmti|num ta3i|mail ta3i|NIN|NIF|CCP ta3i|RIP|RIB|num carte|nkhales f chhar|crédit li 7abit|solde ta3i|montant opération
mon nom|عمري|تاريخ الميلاد|adresse تاعي|نسكن في|profession|numéro تاعي|المايل|NIN|NIF|CCP تاعي|RIP|RIB|رقم carte|salaire تاعي|مبلغ crédit|solde|مبلغ opération""".splitlines()
def words(s):return s.split('|')
def loc(s):return words(s)[l]
def pick(s):return r.choice(words(s))
def make(i,t,k,neg):
    a=l in (1,2) or (l==4 and r.random()<.5)
    def person():
        if a:return r.choice('أحمد أمينة إيمان ياسين ريان منال سعيدة نوال فاطمة يوسف سليم مريم هدى كريم'.split())+' '+pick('بن علي|بوعلام|بلحاج|حمداني|بن عيسى|مرابط|قاسمي|بوشارب|بن عمر|غربي|سعدي')
        return r.choice('Ahmed Amine Yacine Sarah Amina Manel Saida Meriem Lydia Youssef Mehdi Karim Imane Walid'.split())+' '+pick('Ben Ali|Belhadj|Benaissa|Hamdi|Kaci|Saadi|Mansouri|Boualem|Bouchareb|Benkacem|Gharbi')
    p=person()
    q=person()
    while q==p:q=person()
    def digits(n):return ''.join(r.choices('0123456789',k=n))
    def num(n):
        s='0'+digits(n-1)
        return r.choice(['',' ','-']).join(s[j:j+4] for j in range(0,n,4))
    d=datetime.date(2026,12,14)-datetime.timedelta(days=r.randint(7000,24500))
    age=2026-d.year-int((d.month,d.day)>(12,14))
    ph='0'+r.choice('567')+digits(8)
    phone=r.choice([ph,'+213 '+ph[1:4]+' '+ph[4:7]+' '+ph[7:],r.choice([' ','-']).join([ph[:4],ph[4:6],ph[6:8],ph[8:]])])
    def money(n):
        return format(n,',').replace(',',r.choice([' ','']))+' '+pick('دج|دينار' if l in (1,2) else 'DA|DZD')
    street=str(r.randint(1,98))+pick(' حي الندى| شارع الأمل| طريق النخيل| حي الربيع' if a else ' rue des Jasmins| cité des Oliviers| avenue du Printemps| rue des Pins')
    vals=[p,str(age)+loc(' ans| سنة| عام| 3am| سنة'),d.strftime(pick('%d/%m/%Y|%Y-%m-%d|%d.%m.%Y')),street,r.choice(('سعيدة وهران الجزائر قسنطينة سطيف بجاية البليدة تلمسان باتنة معسكر عنابة الجلفة' if a else 'Saida Oran Alger Constantine Sétif Béjaïa Blida Tlemcen Batna Mascara Annaba Djelfa').split()),pick('محاسبة|تعليم|تجارة|تمريض|هندسة|نجارة' if a else 'comptabilité|enseignement|commerce|informatique|menuiserie|médecine'),phone,'client'+digits(7)+'@example.org',num(18),num(15),digits(r.randint(7,10))+pick(' clé |-| / | ')+digits(2),num(20),num(20),num(16),money(r.randint(30,250)*1000),money(r.randint(10,500)*10000),money(r.randint(0,2000000)),money(r.randint(1,3000)*100),q]
    task=words(intents[l*8+t])[k]
    opening=pick(loc('Bonjour|السلام عليكم|سلام|Saha|Bonjour عليكم')+'|'+loc('Bonsoir|مساء الخير|صحا|Salam|سلام عليكم')+'|'+loc('Madame, Monsieur|تحية طيبة|يعطيكم الصحة|3aslama|Salut')+'|')
    end=pick(loc('Merci|شكرا|صحيتو|Sa7itou|Merci بزاف')+'|'+loc('Merci de me guider|أرجو التوضيح|فهموني من فضلكم|Fahmouni svp|جاوبوني svp')+'|'+loc('Dans l’attente de votre retour|في انتظار ردكم|نستنى الرد|Nestena réponse|نستنى votre retour'))
    if neg:
        tail=loc('Quel est le délai|ما مدة الانتظار|شحال نستنى|Ch7al nestena|شحال le délai') if i%2 else loc('Des frais à prévoir|هل توجد رسوم|كاين مصاريف|Kayen frais|كاين des frais')
        body=task+' ? '+tail+' ? '+loc('Référence de suivi|مرجع المتابعة|نمرو المتابعة|Réf suivi|réf المتابعة')+' '+digits(8)
    else:
        base=[[14,15],[17],[17,12],[8,2],[7],[16],[6],[13]][t]
        ids=set(base+r.sample(range(18),r.randint(1,5)))
        if r.random()<.72:ids.add(0)
        if t==2:ids.update([0,18])
        if t!=0 and r.random()<.8:ids.discard(15)
        if t!=3 and r.random()<.7:ids.discard(2)
        fs=words(fields[l])+[loc('bénéficiaire|المستفيد|نبعث ل|neb3at l|bénéficiaire')]
        ids=sorted(ids); r.shuffle(ids)
        sep=pick(' : | = | ')
        parts=[fs[j]+sep+'{'+str(j)+'}' for j in ids]
        if 0 in ids and r.random()<.28:parts.append(loc('signé par|التوقيع|من عند|men 3and|signé par')+' {0}')
        if r.random()<.2:parts.append(loc('réf. dossier|مرجع الملف|نمرو الدوسي|réf dossier|réf الملف')+' '+digits(8))
        if r.random()<.45:
            parts=[{0:loc('Je m’appelle |اسمي |أنا |Ana |أنا '),4:loc('Je réside à |أقيم في |نسكن في |Nsken f |نسكن في '),6:loc('Appelez-moi au |اتصلوا بي على |عيطولي في |3aytouli f |Contactez-moi على '),7:loc('Écrivez-moi à |راسلوني على |ابعثولي في |B3atouli f |Envoyez الرد إلى '),14:loc('Je gagne chaque mois |أتقاضى شهريا |نخلص فالشهر |Nkhales f chhar |سالايري هو ')}.get(j,fs[j]+sep)+'{'+str(j)+'}' for j in ids]+parts[len(ids):]
        parts.insert(r.randrange(len(parts)+1),task+' ?')
        body=r.choice(['. ','\n',' ; ',' — ']).join(parts)
    s=(opening+', ' if opening else '')+body+'. '+end+'.'
    s=s.replace('?.','?').replace('3aytولي','3aytouli')
    text='';ents=[];pos=0; refs={}
    for m in re.finditer(r'{(\d+)}',s):
        text+=s[pos:m.start()];j=int(m[1]);v=vals[j];lab=labels[j%18]
        key=(lab,v)
        if key not in refs:refs[key]=lab+'_'+str(1+sum(x[0]==lab for x in refs))
        ents.append(dict(text=v,label=lab,start=len(text),end=len(text)+len(v),entity_id=refs[key]))
        text+=v;pos=m.end()
    return text+s[pos:],ents
seen=set()
for k,(split,n) in enumerate([('train',1000),('dev',125),('test',125)]):
    rows=[]
    for l,lang in enumerate(langs):
        for t,typ in enumerate(types):
            for i in range(n):
                for trial in range(500):
                    txt,e=make(i,t,k,i<n//25)
                    if txt not in seen:break
                else:raise ValueError('duplicate')
                seen.add(txt)
                rows.append(dict(id='DZ%05d'%len(seen),split=split,language=lang,document_type=typ,template_id=f'{typ}-{lang}-{k}',synthetic=True,text=txt,entities=e))
    r.shuffle(rows)
    with (root/'data'/(split+'.jsonl')).open('w',encoding='utf8') as f:
        for row in rows:print(json.dumps(row,ensure_ascii=False),file=f)

"Zindan Avcıları" adlı, okul ödevi olarak yaptığımız özgün bir zindan temalı kart oyununun 90 kartı için resim tasarlamanı istiyorum. Oyun Windows Forms ile yazıldı; her kartın üst kısmında 4:3 oranında bir resim çerçevesi var.

## Ne istiyorum

Her parti için **tek bir HTML artifact** hazırla:
- Partideki her kart için elle yazılmış bir **SVG illüstrasyon** olsun (`viewBox="0 0 400 300"`).
- Her kartın altında kartın adı, dosya adı ve bir **"PNG indir"** düğmesi olsun. Düğme SVG'yi 800×600 piksel bir canvas'a çizip PNG'ye çevirsin ve tablodaki **dosya adıyla** indirsin (`canvas.toBlob` ve `<a download>`).
- En üstte **"Bu partinin hepsini indir"** düğmesi olsun. Kartları sırayla, aralarında ~400 ms bekleyerek indirsin.
- Sayfa koyu zeminli olsun ve kartları ızgarada göstersin.
- Harici kütüphane ya da harici resim kullanma. Her şey SVG ve düz JavaScript ile olsun.

**Bu mesajda sadece 1. PARTİ'yi yap.** Ben "devam" dedikçe sıradaki partiye geç.

## Görsel stil (bütün kartlarda aynı olsun)

- **Tür:** Karanlık zindan fantazisi, ama esprili. Kart adları komik olduğu için karakterler biraz karikatürize ve sevimli-tehlikeli olsun. Mesela "Mumya Teyze" örgü ören bir mumya, "Vergi Memuru Goblin" gözlüklü ve elinde makbuz olan bir goblin.
- **Teknik:** Vektör illüstrasyon. Gradyanlar, yumuşak gölgeler, belirgin koyu kontur çizgisi olsun. Sahne derinliği için arka planda taş duvar, mağara ya da zindan dokusu olsun.
- **Palet:** Zemin koyu taş tonları (`#15130F`, `#2A251E`, `#221E18`). Vurgular eski altın (`#C9A227`, `#E8C766`), meşale turuncusu (`#E07B24`) ve kan kırmızısı (`#8E1B1B`). Konuya göre başka renkler de serbest (ör. sarmaşık yeşili, büyü moru, buz mavisi), ama genel hava karanlık ve sıcak ışıklı kalsın.
- **Işık:** Meşale ışığı gibi tek yönlü, sıcak bir ışık ve kenarlara doğru kararma olsun.
- **Kompozisyon:** Ana figür ortada ve büyük olsun. Resim kartta kırpılabildiği için önemli kısımlar ortadaki %70'lik alanda kalsın. Kenarlarda sadece arka plan olsun.
- **Yazı yok:** Resmin içinde harf, sayı ya da yazı olmasın (kart adı kartta zaten yazıyor).
- **Özgünlük:** Var olan hiçbir oyunun, filmin ya da markanın karakterini, logosunu veya çizim tarzını taklit etme. Tamamen özgün tasarımlar olsun.

## Kartlar

### 1. PARTİ: Canavarlar (1-14)
| Kart | Dosya adı | Ne çizilmeli |
|---|---|---|
| Huysuz Tavuk | `huysuz-tavuk.png` | Kaşları çatık, tüyleri kabarmış, saldırmaya hazır öfkeli bir tavuk |
| Bodrum Faresi | `bodrum-faresi.png` | Bir ayakkabıyı kemiren, iri dişli kurnaz fare |
| Hırçın Mantar | `hircin-mantar.png` | Sinirli yüzü olan, etrafına zehirli spor püskürten mantar |
| Sümüklü Salyangoz | `sumuklu-salyangoz.png` | Arkasında parlak sümük izi bırakan, tembel bakışlı dev salyangoz |
| Kemik Torbası | `kemik-torbasi.png` | Kemiklerini zar zor bir arada tutan, takırdayan küçük iskelet |
| Kör Yarasa Sürüsü | `kor-yarasa-surusu.png` | Gözleri kapalı, birbirine çarpan yarasa sürüsü |
| Zombi Postacı | `zombi-postaci.png` | Şapkalı, çantası fatura dolu zombi postacı |
| Kızgın Kurabiye | `kizgin-kurabiye.png` | Çikolata parçalı, dişlerini gösteren canlı ve öfkeli kurabiye |
| Kuduz Kirpi | `kuduz-kirpi.png` | Dikenleri diken diken, ağzı köpüklü, gözleri dönmüş kirpi |
| Paslı Zırh Hayaleti | `pasli-zirh-hayaleti.png` | İçi boş, yeşilimsi hayalet ışığı saçan paslı şövalye zırhı |
| Gece Baykuşu | `gece-baykusu.png` | Dev sarı gözlü, pençeleri açık, ay ışığında süzülen baykuş |
| Vergi Memuru Goblin | `vergi-memuru-goblin.png` | Gözlüklü, elinde uzun makbuz rulosu ve damga olan goblin |
| Çamur Golemi | `camur-golemi.png` | Damlayan çamurdan yapılmış iri, ağır golem |
| Mumya Teyze | `mumya-teyze.png` | Sargıları arasından örgü ören, gözlüklü yaşlı mumya |

### 2. PARTİ: Canavarlar (15-27)
| Kart | Dosya adı | Ne çizilmeli |
|---|---|---|
| Bataklık Cadısı | `bataklik-cadisi.png` | Sisli bataklıkta kazanının başında, sivri şapkalı yeşil tenli cadı |
| Dev Örümcek | `dev-orumcek.png` | Ağının ortasında bekleyen, çok gözlü kocaman örümcek |
| Uyuyan Ejder Yavrusu | `uyuyan-ejder-yavrusu.png` | Altın yığınının üstünde kıvrılıp uyuyan, burnundan duman çıkan küçük ejder |
| Hortlak Korsan | `hortlak-korsan.png` | Göz bantlı, üç köşe şapkalı, yarı saydam iskelet korsan |
| Lanetli Şövalye | `lanetli-sovalye.png` | Kara zırhlı, miğferinin içinden kırmızı gözleri parlayan ölü şövalye |
| Taş Trol | `tas-trol.png` | Kayadan yapılmış gibi görünen, sopa taşıyan iri trol |
| Ork Savaş Reisi | `ork-savas-reisi.png` | Savaş boyalı, kafatası süslü zırhlı, baltalı ork lideri |
| Vampir Kont | `vampir-kont.png` | Yüksek yakalı pelerinli, sivri dişli, zarif vampir |
| Kristal Örümcek Kraliçe | `kristal-orumcek-kralice.png` | Gövdesi parlak kristallerden oluşan, taçlı dev örümcek |
| Kükreyen Minotor | `kukreyen-minotor.png` | Burnundan buhar çıkan, iki ağızlı baltalı boğa başlı dev |
| Gölge Lich | `golge-lich.png` | Mor büyü ışığı saçan, taçlı, cüppeli iskelet büyücü |
| Kadim Kızıl Ejder | `kadim-kizil-ejder.png` | Kanatları açık, ağzından alev saçan heybetli kızıl ejder |
| Kaos Lordu | `kaos-lordu.png` | Boynuzlu, etrafında girdap gibi kara enerji dönen korkunç lord |

### 3. PARTİ: Lanetler, ırklar, sınıflar, geliştiriciler
| Kart | Dosya adı | Ne çizilmeli |
|---|---|---|
| Kara Kedi | `kara-kedi.png` | Önünden geçen, gözleri parlayan uğursuz kara kedi |
| Kurbağa Öpücüğü | `kurbaga-opucugu.png` | Dudaklarını büzmüş, öpücük bekleyen taçlı kurbağa |
| Şapka Uçtu | `sapka-uctu.png` | Rüzgârda havaya uçan bir şapka ve onu kapmaya çalışan el |
| Zırh Paslandı | `zirh-paslandi.png` | Pas lekeleriyle kaplanıp parçalanan zırh |
| Ayakkabı Kurdu | `ayakkabi-kurdu.png` | Bir botun içinden çıkan, deri kemiren kurt |
| Eşya Hırsızı Cin | `esya-hirsizi-cin.png` | Elinde çaldığı yüzük ve hançerle kaçan, sırıtan mavi cin |
| Kimlik Bunalımı | `kimlik-bunalimi.png` | Birbirine karışan maskeler arasında şaşkın bir silüet |
| Ayna Laneti | `ayna-laneti.png` | İçinden çarpık bir yansıma uzanan çatlak, süslü ayna |
| Talihsizlik | `talihsizlik.png` | Başının üstünde yağmur bulutu, kırık ayna ve kara kedi olan bahtsız maceracı |
| Cebi Delik | `cebi-delik.png` | Delik bir keseden yere dökülen altınlar ve kartlar |
| Elf | `elf.png` | Uzun kulaklı, yaylı, zarif ve çevik elf kahraman |
| Cüce | `cuce.png` | Örgülü sakallı, çekiçli, sırtında bir sürü eşya taşıyan cüce |
| Ork | `ork.png` | Dişleri dışarı taşan, kaslı, kendinden emin ork kahraman |
| Goblin | `goblin.png` | Altın keseleriyle pazarlık eden kurnaz goblin tüccar |
| Barbar | `barbar.png` | Kürk giymiş, kocaman kılıçlı, öfkeyle bağıran barbar |
| Sihirbaz | `sihirbaz.png` | Yıldızlı cüppeli, elinden büyü ışığı çıkan yaşlı sihirbaz |
| Rahip | `rahip.png` | Kutsal sembollü cübbeli, elinde ışık saçan asası olan rahip |
| Ozan | `ozan.png` | Tüylü şapkalı, lavta çalan neşeli gezgin ozan |
| Kudurmuş | `kudurmus.png` | Gözleri kırmızı parlayan, ağzı köpüren öfke girdabında bir canavar silüeti |
| Dev Boyutlu | `dev-boyutlu.png` | Küçük bir kahramanın tepesinde dikilen, devasa boyuta büyümüş canavar ayağı ve gölgesi |
| Zırhlı | `zirhli.png` | Perçinli plaka zırh giydirilmiş bir canavar |
| Yaşlı ve Yorgun | `yasli-ve-yorgun.png` | Bastonlu, gözlüklü, esneyen yaşlı canavar |
| Bebek | `bebek.png` | Emzikli, minicik, sevimli bir bebek canavar |
| Uykulu | `uykulu.png` | Gece şapkalı, sopasına yaslanıp uyuyan canavar |
| Kalabalık Zindan | `kalabalik-zindan.png` | Bir zindan koridoruna doluşmuş, birbirini iten çeşit çeşit canavar |

### 4. PARTİ: Eşyalar (1-13)
| Kart | Dosya adı | Ne çizilmeli |
|---|---|---|
| Tencere Miğfer | `tencere-migfer.png` | Kulpu yanından sarkan, miğfer olarak kullanılan çökük tencere |
| Boynuzlu Kask | `boynuzlu-kask.png` | İki büyük boynuzlu demir savaş kaskı |
| Düşünür Şapkası | `dusunur-sapkasi.png` | Üzerinde yıldızlar ve parlayan bir ampul benzeri kristal olan sivri büyücü şapkası |
| Deri Yelek | `deri-yelek.png` | Dikişleri belli, kemerli eski deri yelek |
| Alevli Zırh | `alevli-zirh.png` | Kenarlarından alevler yükselen kızıl plaka zırh |
| Mithril Gömlek | `mithril-gomlek.png` | Gümüşi ışıltılı, ince halkalı zincir zırh gömlek |
| Kutsal Cübbe | `kutsal-cubbe.png` | Altın işlemeli, hafif parlayan beyaz rahip cübbesi |
| Hızlı Çizmeler | `hizli-cizmeler.png` | Kanatçıkları olan, arkasında hız çizgileri bırakan çizmeler |
| Demir Postal | `demir-postal.png` | Perçinli, ağır demir burunlu postal |
| Tavşan Terlikleri | `tavsan-terlikleri.png` | Kulaklı, pofuduk tavşan şeklinde terlikler |
| Paslı Hançer | `pasli-hancer.png` | Ağzı çentikli, paslanmış eski hançer |
| Kısa Kılıç | `kisa-kilic.png` | Sade ama keskin, deri saplı kısa kılıç |
| Çivili Topuz | `civili-topuz.png` | Başı sivri çivilerle kaplı ahşap topuz |

### 5. PARTİ: Eşyalar (14-26)
| Kart | Dosya adı | Ne çizilmeli |
|---|---|---|
| Büyülü Asa | `buyulu-asa.png` | Tepesinde parlayan kristal olan, oymalı büyücü asası |
| Elf Hançeri | `elf-hanceri.png` | Yaprak şeklinde zarif, yeşil ışıltılı elf hançeri |
| Ahşap Kalkan | `ahsap-kalkan.png` | Demir çemberli, yuvarlak tahta kalkan |
| Kale Kapısı Kalkanı | `kale-kapisi-kalkani.png` | Kale kapısından sökülmüş, kocaman kapı-kalkan |
| Dev Balta | `dev-balta.png` | İki ağızlı, insan boyunda dev savaş baltası |
| Savaş Çekici | `savas-cekici.png` | Rün işlemeli, ağır cüce savaş çekici |
| Uzun Yay | `uzun-yay.png` | Gergin kirişli uzun yay ve ok sadağı |
| Ozan Lavtası | `ozan-lavtasi.png` | Kurdeleli, süslü, notalar saçan lavta |
| Ateş Mızrağı | `ates-mizragi.png` | Ucu alev alev yanan uzun mızrak |
| Şans Tılsımı | `sans-tilsimi.png` | Dört yapraklı yonca içeren altın tılsım kolye |
| Kuyruklu Yüzük | `kuyruklu-yuzuk.png` | Kendi kuyruğunu ısıran yılan şeklinde, mücevherli yüzük |
| Gölge Pelerini | `golge-pelerini.png` | Kenarları dumana dönüşen, yarı görünmez kara pelerin |
| Seyyar Top | `seyyar-top.png` | Tekerlekli küçük bir top arabası, fitili yanıyor |

### 6. PARTİ: Tek seferlik kartlar ve Seviye Atla
| Kart | Dosya adı | Ne çizilmeli |
|---|---|---|
| Patlayan İksir | `patlayan-iksir.png` | Fokurdayan, tıpası fırlamak üzere olan kırmızı iksir şişesi |
| Ateş Topu Parşömeni | `ates-topu-parsomeni.png` | Açılan parşömenden fırlayan ateş topu |
| Dev Gücü İksiri | `dev-gucu-iksiri.png` | Kas şeklinde şişe, içinde parlayan turuncu iksir |
| Yağlı Kürdan | `yagli-kurdan.png` | Damla damla yağ akan, silah gibi tutulmuş komik kürdan |
| Buz Bombası | `buz-bombasi.png` | Etrafı don tutmuş, buz kristalleri saçan mavi bomba |
| Görünmezlik İksiri | `gorunmezlik-iksiri.png` | Yarı saydam, içinden arka plan görünen ışıltılı iksir şişesi |
| Altın Kupa | `altin-kupa.png` | Mücevherli, parlayan altın kupa |
| Kayıp Harita | `kayip-harita.png` | Kenarları yanık, üzerinde çarpı işareti olan eski hazine haritası |
| Ustanın Dersi | `ustanin-dersi.png` | Mum ışığında açık bir kitap ve yanında öğreten yaşlı bir usta |
| Şanslı Gün | `sansli-gun.png` | Gökkuşağı altında havaya saçılan altın paralar |
| Dedenin Mirası | `dedenin-mirasi.png` | Tozlu, kilitli eski bir sandık ve içinden taşan hatıralar |
| Torpil | `torpil.png` | Bir kahramanın cebine gizlice altın kese sıkıştıran el |

## Kontrol listesi (her partide)
- Partideki her kartın bir resmi ve indir düğmesi var mı?
- Dosya adları tablodakiyle birebir aynı mı (küçük harf, tireli, `.png`)?
- Resimlerin içinde yazı yok mu, ana figür ortada mı?
- Bütün kartlar aynı stil ve paletle mi çizildi?

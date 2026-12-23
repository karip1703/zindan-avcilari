"""Kurallar penceresinde gösterilen metin (Türkçe ve İngilizce)."""

RULES_TR = """ZİNDAN AVCILARI — KURALLAR ÖZETİ

AMAÇ: Bitiş seviyesine (varsayılan 10) ilk ulaşan oyuncu kazanır. Son seviye mutlaka bir canavar öldürerek alınır.

ZİNDANLAR (oyun başlamadan seçilir, bitiş seviyesi 4-20 arası ayarlanabilir):
• 🕯 Kolay: canavarlar -2 güç, kaçış 4+, 5 kapı + 5 hazine ile başlanır, hedef 8. seviye.
• ⚔ Orta: standart kurallar, kaçış 5+, 4 + 4 kart, hedef 10. seviye.
• 💀 Zor: canavarlar +2 güç, kaçış 6+, 3 + 3 kart, hedef 12. seviye.

BAŞLANGIÇ: Herkes 1. seviye İnsan'dır, zindana göre kapı + hazine kartı alır. Irk, sınıf ve eşya kartlarını hemen oynayabilirsin.

TUR AŞAMALARI
1) Kapıyı Tekmele: Kapı destesinden kart açılır.
   • Canavar → savaşırsın.   • Lanet → hemen sana etki eder.   • Diğer → eline geçer.
2) Canavar çıkmadıysa: 'Bela Ara' (elinden canavar seçip savaş) ya da 'Odayı Yağmala' (kapalı kart çek).
3) Bağış: Elinde 5'ten fazla kart varsa fazlasını seçip 'Bağışla' — en düşük seviyeli oyuncuya gider.
   En düşük seviye sensen kartlar ıskartaya çıkar. Sonra 'Turu Bitir'.

SAVAŞ
• Senin gücün = seviye + kuşandığın eşyalar + bonuslar. Canavar gücü = seviyesi + geliştiriciler.
• Gücün canavardan BÜYÜKSE kazanırsın (Barbar eşitlikte de kazanır): seviye atlar ve hazine çekersin.
• Kazanamıyorsan: tek seferlik kart oyna, 'Yardım İste' (hazine teklif et) ya da kaç.
• Kaçış: zar at, 5 veya üstü gelirse kaçarsın. Kaçamazsan canavarın 'Kötü Şey'i başına gelir.
• Diğer oyuncular savaşa müdahale edebilir: canavar geliştirici, Kalabalık Zindan (+ canavar) ya da lanet oynayarak.
• 'Savaşı Bitir'e basınca diğer oyunculara "Bitirebilir miyim?" diye sorulur. Herkes 'Bitirebilir' deyince savaş biter.
  Bu arada biri kart oynarsa soru iptal olur; durumu değerlendirip yeniden 'Savaşı Bitir'e basarsın.
  60 saniyede cevap vermeyen oyuncu onay vermiş sayılır.
  Aynı bilgisayarda oynarken el başlığının yanındaki ◀ ▶ oklarıyla kendi adını seçip kartlarını oynayabilirsin.
• Yaşayan Ölü bir canavarla savaşılıyorsa elindeki başka bir Yaşayan Ölü'yü doğrudan savaşa ekleyebilirsin.

ZİNDAN DERİNLİĞİ
• Kapıdan çıkan canavarlar senin seviyene göre gelir: seviyen yükseldikçe zayıf canavarlar kaybolur, güçlüler çıkar.
  Nadiren seviyenin çok üstünde bir canavar da çıkabilir. Hedef seviye yükseldikçe desteye 30. seviyeye kadar canavar eklenir.
• Pusu: 5. seviyeden sonra kapıdaki canavarın yanında bazen küçük bir canavar daha çıkar. Yenersen ikisinin de hazinesini alırsın.
• Kolay av: Gücü (geliştiricileriyle) senin seviyenin üçte birinden az olan canavar hazine verir ama seviye vermez.
• Bazı canavarların özel yeteneği var: yardımcın varsa, en yüksek seviyeli sensen ya da tek seferlik güç kartı kullanırsan güçlenenler,
  eşya bonusunun yarısını kopyalayanlar... Kartın üstüne gelince açıklaması görünür.

EŞYALAR
• 1 başlık, 1 zırh, 1 ayakkabı, 2 tek el (ya da 1 çift el) silah kuşanabilirsin. Aksesuarlar sınırsızdır.
• Sadece 1 Büyük eşya taşıyabilirsin (Cüceler hariç).
• Önündeki eşyaya çift tıklayarak kuşan/çıkar. Savaşta eşya değiştirilemez.
• Satış: Eşyaları seçip 'Sat' — istediğin kadar satabilirsin, altın kesende birikir. Kesedeki her 1000 altın = 1 seviye. Son seviye satışla alınmaz.

IRKLAR: Elf (kaçmaya +1, yardım edince seviye), Cüce (sınırsız Büyük eşya, 6 kart), Ork (+1 güç), Goblin (satışta %50 fazla).
SINIFLAR: Barbar (eşitlikte kazanır, 3 karta kadar at → her biri +1 güç), Sihirbaz (3 karta kadar at → kaçmaya +1),
Rahip (Yaşayan Ölülere karşı +3), Ozan (tek başına kazanınca +1 hazine).
Sınıf yeteneği için savaşta bir kart seçip 'Yetenek Kullan' düğmesine bas.

ÖLÜM: Irk, sınıf ve seviye dışında her şeyini kaybedersin; diğer oyuncular cesedini yağmalar.
Sıran gelince zindana göre kapı + hazine kartı çekip yeniden başlarsın.

İPUÇLARI
• Kartın üzerine fareyle gelince tam açıklaması görünür.
• Tek tık: kart seç.  Çift tık: kartı oyna (önündeki eşyada: kuşan/çıkar).
• Üstteki oyuncu kutusuna tıklayarak o oyuncunun önündeki kartları görebilirsin.
• Dil: Ana menüdeki dil düğmesi veya oyunda ⚙ Ayarlar → Dil / Language."""

RULES_EN = """DUNGEON HUNTERS — RULES SUMMARY

GOAL: The first player to reach the winning level (default 10) wins. The winning level must come from killing a monster.

DUNGEONS (chosen before the game; the winning level can be set from 4 to 20):
• 🕯 Easy: monsters -2 strength, escape on 4+, start with 5 door + 5 treasure, goal level 8.
• ⚔ Normal: standard rules, escape on 5+, 4 + 4 cards, goal level 10.
• 💀 Hard: monsters +2 strength, escape on 6+, 3 + 3 cards, goal level 12.

START: Everyone is a level 1 Human and gets door + treasure cards depending on the dungeon. You can play race, class and item cards right away.

TURN PHASES
1) Kick Open the Door: a card is revealed from the door deck.
   • Monster → you fight it.   • Curse → it hits you immediately.   • Anything else → goes to your hand.
2) If no monster appeared: 'Look for Trouble' (pick a monster from your hand and fight it) or 'Loot the Room' (draw a face-down card).
3) Charity: if you hold more than 5 cards, select the extras and 'Donate' them — they go to the lowest-level player.
   If you are the lowest level, the cards are discarded. Then 'End Turn'.

COMBAT
• Your strength = level + equipped items + bonuses. Monster strength = its level + enhancers.
• If your strength is HIGHER you win (a Barbarian also wins ties): you go up a level and draw treasure.
• If you can't win: play a one-shot card, 'Ask for Help' (offer treasure) or run away.
• Escape: roll the die; 5 or more and you get away. If not, the monster's 'Bad Stuff' happens to you.
• Other players can interfere: play a monster enhancer, Crowded Dungeon (+ a monster) or a curse.
• Pressing 'Resolve Combat' asks the other players "May I finish?". The combat ends once everyone says 'Go ahead'.
  If someone plays a card meanwhile, the question is cancelled; rethink and press 'Resolve Combat' again.
  A player who doesn't answer within 60 seconds counts as agreeing.
  When several people share one computer, use the ◀ ▶ arrows next to the hand title to pick your name and play your own cards.
• When fighting an Undead monster, you can add another Undead from your hand straight into the fight.

DUNGEON DEPTH
• Monsters behind the door match your level: as you go up, weak monsters disappear and strong ones show up.
  Once in a while a monster far above your level may appear. Higher winning levels add monsters up to level 30 to the deck.
• Ambush: from level 5 on, a small extra monster sometimes joins the one behind the door. Win and you take the treasure of both.
• Easy prey: a monster whose level (with enhancers) is below a third of your level gives treasure but no level.
• Some monsters have special abilities: they grow stronger if you have a helper, if you are the highest-level player, or when one-shot
  strength cards are used; others copy half of your gear bonus. Hover over the card to read it.

ITEMS
• You can equip 1 headgear, 1 armor, 1 footgear and 2 one-hand (or 1 two-hand) weapons. Accessories are unlimited.
• You can carry only 1 Big item (except Dwarves).
• Double-click an item on your table to equip/unequip it. Equipment can't be changed during combat.
• Selling: select items and press 'Sell' — sell as many as you like; the gold goes to your purse. Every 1000 gold in your purse = 1 level. The winning level can't be bought.

RACES: Elf (+1 to escape, a level for helping), Dwarf (any number of Big items, 6 cards), Orc (+1 strength), Goblin (50% more gold when selling).
CLASSES: Barbarian (wins ties; discard up to 3 cards → +1 strength each), Wizard (discard up to 3 cards → +1 to escape each),
Cleric (+3 against the Undead), Bard (+1 treasure when winning alone).
To use a class ability, select a card during combat and press 'Use Ability'.

DEATH: You lose everything except race, class and level; the other players loot your corpse.
On your next turn you start again with door + treasure cards depending on the dungeon.

TIPS
• Hover over a card to see its full description.
• Click: select a card.  Double-click: play it (on your table: equip/unequip).
• Click a player box at the top to see the cards on that player's table.
• Language: the language button in the main menu, or ⚙ Settings → Dil / Language in the game."""

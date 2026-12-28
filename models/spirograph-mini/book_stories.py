"""A little story or fact for every picture: title -> (English, Bulgarian). At most 7 lines on the page."""

STORIES = {
    # --- big round ring
    "Kite Dance": (
        "Three kites are dancing in the wind: a red one, an orange one and a purple one. Suddenly a turquoise one shoots in between them. Which one do you think will fly highest?",
        "Три хвърчила танцуват на вятъра: червено, оранжево и лилаво. Изведнъж между тях се стрелва едно тюркоазено. Кое според теб ще литне най-високо?"),
    "Star Ribbon": (
        "At the fair a girl tied four ribbons to a stick and spun round as fast as she could. Red, orange, green and blue chased each other through the air and made a star.",
        "На панаира едно момиче върза четири панделки на пръчка и се завъртя с все сила. Червената, оранжевата, зелената и синята се гониха във въздуха и направиха звезда."),
    "Compass Rose": (
        "Old sea maps have a star like this on them. It is called a compass rose and shows the sailors where north is. Which of your blue points will show north?",
        "На старите морски карти има такава звезда. Нарича се роза на ветровете и показва на моряците къде е север. Кой от твоите сини върхове ще сочи на север?"),
    "Dandelion": (
        "Blow on a dandelion, and its seeds sail away on tiny parachutes. Each of them can grow into a new flower. Make a wish before you blow!",
        "Духни глухарчето и семенцата му ще отлетят с мънички парашути. От всяко може да порасне ново цвете. Намисли си желание, преди да духнеш!"),
    "Sunflower": (
        "Young sunflowers turn to follow the sun all day long. And what looks like one big flower is really hundreds of tiny ones, packed close together in the middle.",
        "Младите слънчогледи се обръщат след слънцето по цял ден. А това, което прилича на едно голямо цвете, всъщност са стотици мънички цветчета, сгушени в средата."),
    "Snow Flower": (
        "Real snowflakes have six arms. This one grew in the garden of the Snow Queen, where everything is twice as grand. So it has twelve!",
        "Истинските снежинки имат шест лъча. Тази е пораснала в градината на Снежната кралица, където всичко е двойно по-пищно. Затова има дванайсет!"),
    "Windmill": (
        "The miller's windmill turns so fast that nobody can count its sails. The wind does all the work, and the grain becomes flour for bread and pancakes.",
        "Мелницата се върти толкова бързо, че никой не може да преброи крилата ѝ. Вятърът върши цялата работа, а зърното става на брашно за хляб и палачинки."),
    "Lace Doily": (
        "Grandma's lace is made of thread and lots and lots of holes. Put a cup on your drawing and invite your teddy bear to tea.",
        "Дантелата на баба е направена от конец и много, много дупчици. Сложи чашка върху рисунката си и покани мечето на чай."),
    "Sun Crown": (
        "When the Moon covers the whole Sun, the sky goes dark and a shining crown appears around it. But never look at the Sun without special glasses!",
        "Когато Луната закрие цялото Слънце, небето потъмнява, а около Слънцето засиява корона. Но никога не го гледай без специални очила!"),
    "Spider Web": (
        "A spider makes the silk for its web all by itself. Many garden spiders build a new web every day, and they eat up the old one first!",
        "Паякът сам си прави нишката за паяжината. Много градински паяци плетат нова паяжина всеки ден, а старата преди това я изяждат!"),
    # --- small round ring
    "Atom": (
        "Everything is made of atoms: you, your pencil and even the Moon. They are so small that more than a million of them fit side by side on the tip of a pencil.",
        "Всичко е направено от атоми: ти, моливът ти и дори Луната. Те са толкова малки, че на острието на молива се побират повече от милион, наредени един до друг."),
    "Clover Knot": (
        "Most clovers have three leaves. One with four is very rare, and people say it brings luck. To find one you need sharp eyes and a lot of patience.",
        "Повечето детелини имат три листенца. Четирилистната е голяма рядкост и казват, че носи късмет. За да я намериш, ти трябват зорки очи и много търпение."),
    "Water Lily": (
        "A frog jumped onto a water lily and said: “This is my boat!” The lily said nothing. It just held on to the bottom of the pond with its long stem.",
        "Една жаба скочи върху водна лилия и каза: „Това е моята лодка!“ Лилията нищо не отвърна. Само се държеше с дългото си стъбло за дъното на езерото."),
    "Star Basket": (
        "A little star fell into a basket. Nobody wanted to take it out, because now the basket glowed at night. The cat slept beside it and dreamed of the sky.",
        "Една звездичка падна в кошница. Никой не искаше да я извади, защото кошницата вече светеше нощем. Котката спеше до нея и сънуваше небето."),
    "Nine Petals": (
        "Three fairies found a flower with nine petals. Each of them got three, and nobody had to cry. What would they do if a fourth fairy came along?",
        "Три феи намериха цвете с девет листенца. Всяка получи по три и никоя не се разплака. Какво ли ще правят, ако дойде и четвърта?"),
    "Ice Crystal": (
        "On very cold mornings the frost draws on the windows: feathers, ferns and stars. By noon the sun has wiped them all away. Your drawing will last longer.",
        "В много студени утрини скрежът рисува по прозорците пера, папрати и звезди. До обяд слънцето ги изтрива. Твоята рисунка ще остане по-дълго."),
    "Pinwheel": (
        "Blow gently, and it turns slowly. Blow hard, and all the colours run together. What would happen if an elephant blew on it?",
        "Духнеш ли леко, тя се върти бавно. Духнеш ли силно, цветовете се сливат. А какво ли ще стане, ако я духне слон?"),
    "Thistle": (
        "The thistle is so prickly that nobody wants to pick it. Only the donkey says: “Delicious!” Bees and butterflies love its purple flowers too.",
        "Бодилът толкова боде, че никой не иска да го откъсне. Само магарето казва: „Вкуснотия!“ Пчелите и пеперудите също обичат лилавите му цветове."),
    "Cog Star": (
        "Inside an old clock lived a wheel shaped like a star. Once it stopped to rest, and it was lunchtime all day long. Now it keeps turning: tick, tock!",
        "В един стар часовник живееше колелце с форма на звезда. Веднъж то спря да си почине и цял ден беше време за обяд. Оттогава все се върти: тик-так!"),
    "Sea Urchin": (
        "A sea urchin looks like a ball of needles. It walks on hundreds of tiny feet, and its mouth is underneath. Look at it, but don't step on it!",
        "Морският таралеж прилича на топка с игли. Ходи на стотици мънички крачета, а устата му е отдолу. Гледай го, но не го настъпвай!"),
    # --- oval ring
    "Dragonfly": (
        "A dragonfly has four wings and can move each of them on its own. It can fly forwards and backwards and even stop in mid-air, like a helicopter.",
        "Водното конче има четири крила и може да движи всяко поотделно. Лети напред и назад и дори спира във въздуха като хеликоптер."),
    "Bird Nest": (
        "Twig by twig, the blackbird builds her nest. To make it nice and round, she sits inside and turns round and round, just like your wheel in the ring.",
        "Клонче по клонче косът си строи гнездо. За да стане хубаво и кръгло, птицата сяда вътре и се върти ли, върти, точно като твоето колелце в пръстена."),
    "Peacock": (
        "The peacock opens his tail like a giant fan. The feathers have spots that look like eyes. The peahen looks at him and thinks: “What a show-off!”",
        "Паунът разперва опашката си като огромно ветрило. По перата има петна, които приличат на очи. Женската го поглежда и си мисли: „Ама че фукльо!“"),
    "Galaxy": (
        "Our galaxy is called the Milky Way. The Sun is only one of its billions of stars. On a dark summer night you can see it as a pale band across the sky.",
        "Нашата галактика се нарича Млечен път. Слънцето е само една от милиардите ѝ звезди. В тъмна лятна нощ тя се вижда като бледа ивица през небето."),
    "Fish Scales": (
        "A fish wears its scales like the tiles on a roof, one over the other. They have rings, a bit like a tree, and from them scientists can tell how old the fish is.",
        "Рибата носи люспите си като керемиди на покрив, една върху друга. По тях има кръгове, почти като при дърветата, и учените познават на колко години е рибата."),
    "Woven Basket": (
        "Over, under, over, under: that is how a basket is woven. This one is for cherries. Or for a kitten that wants to sleep among the cherries.",
        "Отгоре, отдолу, отгоре, отдолу: така се плете кошница. Тази е за череши. Или за котенце, което иска да спи сред черешите."),
    "Starfish": (
        "If a starfish loses an arm, it can grow a new one. It has no brain at all, but it has a tiny eye at the end of each arm.",
        "Ако морската звезда изгуби лъч, може да ѝ порасне нов. Тя изобщо няма мозък, но на върха на всеки лъч има по едно мъничко око."),
    "Turtle": (
        "The turtle never has to hurry home, because it carries its house on its back. When it wants some peace and quiet, it just pulls in its head.",
        "Костенурката никога не бърза да се прибере, защото носи къщата на гърба си. Когато иска малко тишина, просто си скрива главата."),
    "Autumn Leaf": (
        "In autumn the leaves turn yellow, orange and red and fall. One leaf held on tight until the first snow. It wanted to see what white looks like.",
        "Наесен листата стават жълти, оранжеви и червени и падат. Едно листо се държа здраво чак до първия сняг. Искаше да види как изглежда бялото."),
    "Carnival": (
        "Today everyone is dressed up. The dog is a lion, the lion is a mouse, and the mouse says it is an elephant. What would you like to be?",
        "Днес всички са с костюми. Кучето е лъв, лъвът е мишка, а мишката твърди, че е слон. А ти в какво искаш да се преоблечеш?"),
    # --- rounded square ring
    "Garden Gate": (
        "Behind the old gate is a secret garden. Who lives there: a hedgehog, a gnome or a very small dragon? There is room in the middle to draw them.",
        "Зад старата порта има тайна градина. Кой живее там: таралеж, джудже или много малък дракон? В средата има място да го нарисуваш."),
    "Gift Wrap": (
        "The present is wrapped, and nobody knows what is inside. It doesn't rattle, and it doesn't smell of chocolate. But wait... did it just move?",
        "Подаръкът е опакован и никой не знае какво има вътре. Не трака и не мирише на шоколад. Но чакай... той току-що помръдна ли?"),
    "Bathroom Tile": (
        "An ant was walking across the bathroom floor. “What a beautiful tile!” it said, and walked round it eight times. That made it late for lunch.",
        "Една мравка вървеше по пода в банята. „Каква красива плочка!“ каза тя и я обиколи осем пъти. Така закъсня за обяд."),
    "Quilt": (
        "This quilt is sewn from old things: a red shirt, an orange curtain and blue trousers. If you sleep under it, you dream of everything they have seen.",
        "Това одеяло е ушито от стари неща: червена риза, оранжево перде и син панталон. Ако спиш под него, сънуваш всичко, което те са видели."),
    "Window": (
        "It is raining, and two drops are racing down the window. The left one is winning... no, the right one! Oh, now they have become one big drop.",
        "Вали дъжд и две капки се надбягват по прозореца. Лявата води... не, дясната! О, сега станаха една голяма капка."),
    "Picnic Table": (
        "There is bread, cheese and strawberries on the table. The ants have already seen it. They are standing in line and waiting politely. Well, almost.",
        "На масата има хляб, сирене и ягоди. Мравките вече ги видяха. Наредиха се на опашка и чакат възпитано. Е, почти."),
    "Cushion": (
        "The princess slept on twenty mattresses and still felt the pea. The cat slept on one cushion and felt nothing at all. Who had the better night?",
        "Принцесата спа върху двайсет дюшека и пак усети граховото зърно. Котката спа на една възглавничка и нищо не усети. Кой се наспа по-добре?"),
    "Fireworks": (
        "First it is dark and quiet. Then: boom! Light is faster than sound. So if the fireworks are far away, you see the flash first and hear the bang later.",
        "Първо е тъмно и тихо. После: бум! Светлината е по-бърза от звука. Затова, ако фойерверките са далече, първо виждаш блясъка, а после чуваш гърмежа."),
    "Fairground": (
        "The big wheel goes up, the merry-go-round goes round, and the candy floss sticks to everyone's nose. Just one more ride before we go home?",
        "Виенското колело се издига, въртележката се върти, а захарният памук лепне по носовете. Само още веднъж, преди да се приберем?"),
    "Crossroads": (
        "Four cars came to the crossroads at the same moment. “After you!” said the first. “No, after you!” said the others. They may still be standing there.",
        "Четири коли стигнаха кръстопътя едновременно. „След вас!“ каза първата. „Не, след вас!“ казаха другите. Може би още стоят там."),
    # --- rounded triangle ring
    "Paper Plane": (
        "Fold, aim, throw! The paper plane flies over the table and over the cat and lands in the soup. The pilot climbs out and asks for a spoon.",
        "Сгъни, прицели се, хвърли! Хартиеният самолет прелита над масата и над котката и каца в супата. Пилотът слиза и моли за лъжица."),
    "Mountain Tops": (
        "The higher you climb, the colder it gets. That is why very high mountains have snow even in summer. Would you like to build a snowman in July?",
        "Колкото по-нагоре се качваш, толкова по-студено става. Затова по много високите планини има сняг дори през лятото. Искаш ли да направиш снежен човек през юли?"),
    "Paper Chain": (
        "Cut strips of coloured paper and glue them into rings, each one through the last. That makes a paper chain. How many rings would go round your room?",
        "Нарежи ленти от цветна хартия и ги залепи на халки, всяка през предишната. Така става хартиена верижка. Колко халки ще стигнат за цялата ти стая?"),
    "Origami": (
        "Origami is the Japanese art of folding paper. From one sheet, without scissors, you can make a crane, a boat or a frog. Some of the frogs can even jump!",
        "Оригами е японското изкуство да сгъваш хартия. От един лист, без ножица, можеш да направиш жерав, лодка или жаба. Някои от жабите дори скачат!"),
    "Whirligig": (
        "A spinning top can stand on its tip only while it is turning. When it gets slow, it starts to wobble and falls over. Can you spin round without getting dizzy?",
        "Пумпалът стои на върха си само докато се върти. Когато се забави, започва да се клати и пада. А ти можеш ли да се въртиш, без да ти се завие свят?"),
    "Tangled Kites": (
        "The wind was playing with some kites and tied their strings in a knot. “Now you have to fly together!” it laughed. And that was much more fun.",
        "Вятърът си играеше с хвърчилата и върза конците им на възел. „Сега ще летите заедно!“ засмя се той. А така се оказа много по-весело."),
    "Magic Star": (
        "This star grants a wish for every point. Touch the points one by one and wish, but don't say it aloud. The last wish has to be for somebody else.",
        "Тази звезда изпълнява по едно желание за всеки връх. Докосвай върховете един по един и си пожелавай наум. Последното желание трябва да е за някой друг."),
    "Bramble": (
        "Brambles have sharp thorns, but brave fingers get a reward: blackberries! At first they are green, then red. Only the black ones are sweet.",
        "Къпината има остри бодли, но смелите пръсти получават награда: къпини! Първо са зелени, после червени. Само черните са сладки."),
    "Campfire": (
        "The sparks fly up and want to become stars. Someone is telling a story, and someone is burning a sausage. “It was a dark, dark night...”",
        "Искрите политат нагоре и искат да станат звезди. Някой разказва история, а на някого му изгаря наденичката. „Беше тъмна, тъмна нощ...“"),
    "Ball of Yarn": (
        "Grandma wanted to knit a scarf. The cat wanted to play. Now the yarn goes round the table, under the sofa and three times round Grandpa.",
        "Баба искаше да плете шал. Котката искаше да играе. Сега преждата минава около масата, под дивана и три пъти около дядо."),
    # --- peanut ring
    "Race Track": (
        "Ready, steady, go! The red car is in front, but the orange one is catching up. The snail on the purple line is in no hurry. It has brought sandwiches.",
        "Готови, старт! Червената кола води, но оранжевата я настига. Охлювът на лилавата линия изобщо не бърза. Той си носи сандвичи."),
    "Bow Tie": (
        "The penguin was invited to a party. “I'm already dressed!” it said. Then it put on a colourful bow tie after all, because a party is a party.",
        "Поканиха пингвина на празник. „Аз вече съм облечен!“ каза той. Но после все пак си сложи пъстра папийонка, защото празникът си е празник."),
    "Peanut Shell": (
        "Peanuts don't grow on trees. The plant pushes them into the ground, and there they ripen. They aren't even real nuts: they are cousins of peas and beans!",
        "Фъстъците не растат по дърветата. Растението ги пъха в земята и те узряват там. Дори не са истински ядки, а братовчеди на граха и боба!"),
    "Infinity": (
        "Lay the number 8 on its side, and you get the sign for infinity. It means: this never ends. Follow a line with your finger. Do you ever get to the end?",
        "Ако легне настрани, числото 8 става знак за безкрайност. Той означава: това никога не свършва. Проследи някоя линия с пръст. Стигаш ли до края?"),
    "Ladybird Path": (
        "A ladybird can eat dozens of greenfly in a single day. After a meal like that she needs some exercise: once round the whole path, please!",
        "Калинката може да изяде десетки листни въшки само за един ден. След такъв обяд трябва да се раздвижи: една обиколка по пътеката, моля!"),
    "Two Suns": (
        "Some planets really do have two suns. If you stood on one of them, you could have two shadows. Which of them would you play tag with?",
        "Някои планети наистина имат две слънца. Ако стоиш на такава планета, може да имаш две сенки. С коя от тях ще играеш на гоненица?"),
    "Caterpillar": (
        "The caterpillar eats and eats until its skin gets too tight. Luckily there is a bigger one underneath. And one day it will have wings!",
        "Гъсеницата яде ли, яде, докато кожата ѝ отеснее. За щастие отдолу има нова, по-голяма. А един ден ще има и крила!"),
    "Spectacles": (
        "The owl had lost its glasses. It looked in the tree, under the tree and even in the teapot. And where were they? On its beak, of course!",
        "Бухалът си изгуби очилата. Търси ги на дървото, под дървото и дори в чайника. А къде бяха? На клюна му, разбира се!"),
    "Double Star": (
        "Many stars that look like one are really two. They circle round each other like dancers holding hands. Often you need a telescope to see both of them.",
        "Много звезди, които изглеждат като една, всъщност са две. Те кръжат една около друга като танцьори, хванати за ръце. Често само с телескоп се виждат и двете."),
    "Butterfly Wings": (
        "A butterfly's wings are covered with thousands of tiny scales, as fine as dust. They give the wings their colours. And butterflies taste with their feet!",
        "Крилата на пеперудата са покрити с хиляди мънички люспици, фини като прах. От тях идват цветовете ѝ. А вкуса пеперудите усещат с краката си!"),
}

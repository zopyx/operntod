"""Sprachspezifisches Vokabular für die mehrsprachige Recherche."""
import re

# Zusätzliche Handlungs-Überschriften
PLOT_EXTRA = (r"intrigue|argument|argumento|sinopse|resumen|sipnosis|historia|storia|"
              r"intreccio|soggetto|argomento|inhoud|verhaal|samenvatting|сюжет|fabuła|"
              r"děj|obsah|handling|juoni|onella|עלילה|konu|özet|resumo|trama|sinossi|"
              r"storyline|нәфис|plot")

DEATH = {
    "en": r"\b(dies|died|dying|death|dead|kill(s|ed)?|murder(s|ed)?|stab(s|bed)?|poison(s|ed)?|"
          r"drown(s|ed)?|suicide|hang(s|ed)?|slain|slays|corpse|perish(es|ed)?|"
          r"takes his own life|takes her own life|ends her life|ends his life|"
          r"shot|executed|beheaded|buried alive|funeral pyre)\b",
    "it": r"muore|muoiono|mor[ìi]|morte|uccide|ucciso|uccisa|assassin\w*|suicid\w*|avvelena\w*|"
          r"giustiziat\w*|impiccat\w*|anneg\w*|trapass\w*|perisce|per[ìi]|cade morto|si toglie la vita|"
          r"colpito a morte|ferito mortalmente",
    "fr": r"meurt|meurent|mort[es]?\b|tu[ée]e?s?\b|assassin\w*|suicid\w*|empoisonn\w*|ex[ée]cut\w*|"
          r"pendu\w*|noy[ée]\w*|p[ée]rit|d[ée]c[èe]de|trouve la mort|se donne la mort|mortellement",
    "es": r"muere|mueren|muri[óo]|muerte|mata|matan|mat[óo]|asesin\w*|suicid\w*|envenen\w*|ejecutad\w*|"
          r"ahorc\w*|ahog\w*|perece|perecen|fallece|se quita la vida|mortalmente",
    "pt": r"morre|morrem|morreu|morte|mata|matam|matou|assassin\w*|suic[íi]d\w*|envenen\w*|executad\w*|"
          r"enforcad\w*|afog\w*|perece|falece|tira a pr[óo]pria vida|mortalmente",
    "nl": r"sterft|sterven|stierf|dood|doodt|doden|vermoord\w*|zelfmoord|vergiftig\w*|ge[ëe]xecuteerd\w*|"
          r"opgehangen|verdrink\w*|komt om het leven|overlijdt|dodelijk",
    "ru": r"умирает|умирают|умер\w*|смерт\w*|убива\w*|убит\w*|самоубийств\w*|отрав\w*|казн\w*|"
          r"повешен\w*|тонет|утонул\w*|гибнет|погиба\w*|скончал\w*|смертельно",
    "uk": r"помирає|помирають|помер\w*|смерт\w*|вбива\w*|вбит\w*|самогубств\w*|отруєн\w*|страч\w*|"
          r"повішен\w*|тоне|потонув\w*|гине|загинув\w*",
    "pl": r"umiera|umierają|umarł\w*|śmierć|śmierci|zabija|zabity|zabita|samobójstw\w*|otru\w*|"
          r"stracon\w*|powieszon\w*|tonie|ginie|zginął|zmarł\w*|śmiertelnie",
    "cs": r"um[íi]r[áa]\w*|zemřel\w*|smrt\w*|zab[íi]j[íi]\w*|zabit\w*|sebevražd\w*|otr[áa]v\w*|"
          r"popraven\w*|oběšen\w*|uton\w*|hyne|zahyne|smrtelně",
    "sk": r"umiera|umrel\w*|smrť|smrte\w*|zabíja|zabit\w*|samovražd\w*|otráv\w*|poprav\w*|"
          r"obesen\w*|utop\w*|zahynie|zomrel\w*",
    "sl": r"umre|umrejo|umrl\w*|smrt\w*|ubije|ubit\w*|samomor\w*|zastrup\w*|usmrčen\w*|"
          r"obesil\w*|utone|utopil\w*|umre za",
    "hr": r"umire|umiru|umro|smrt\w*|ubija|ubijen\w*|samoubojstv\w*|otrov\w*|pogubljen\w*|"
          r"obješen\w*|utapa|utopio|gine|poginuo",
    "sr": r"умире|умиру|умро|смрт\w*|убија|убијен\w*|самоубиств\w*|отров\w*|погубљен\w*|"
          r"обешен\w*|утопио|гине|погинуо",
    "bg": r"умира|умират|умрял\w*|смърт\w*|убива|убит\w*|самоубийств\w*|отров\w*|екзекутиран\w*|"
          r"обесен\w*|удавя|загива|загинал\w*",
    "ro": r"moare|mor|moartea|moarte|ucide|ucis\w*|sinucid\w*|otr[ăa]v\w*|executat\w*|"
          r"spânzurat\w*|înecat\w*|piere|moare|deces",
    "hu": r"meghal|meghalnak|halt meg|halál\w*|megöl|meggyilkol\w*|öngyilkos\w*|mérgez\w*|"
          r"kivégez\w*|felakaszt\w*|fullad\w*|elhunyt|életét veszti",
    "fi": r"kuolee|kuolevat|kuoli|kuolema\w*|tappaa|tapetaan|murha\w*|itsemurha\w*|myrkyt\w*|"
          r"teloitetaan|hirtet\w*|hukkuu|menehtyy|saa surmansa",
    "sv": r"dör|dör|dog|död\w*|dödar|dödas|mörda\w*|självmord\w*|förgifta\w*|avrät\w*|"
          r"hängs|drunknar|omkommer|avlider|sätter livet till",
    "da": r"dør|døde|død\w*|dræber|dræbes|myrde\w*|selvmord\w*|forgiftet|henrettet|hængt|"
          r"drukner|omkommer|går bort",
    "no": r"dør|døde|døden|drap|dreper|drepes|myrdes|selvmord|forgiftet|henrettet|hengt|"
          r"drukner|omkommer|avgår ved døden",
    "is": r"deyr|dó|dauð\w*|drepur|drepinn|sjálfsmorð|eitrað|tekinn af lífi|hengdur|"
          r"drukknar|farast",
    "el": r"πεθαίνει|πεθαίνουν|θάνατ\w*|σκοτώνει|δολοφον\w*|αυτοκτον\w*|δηλητηριάζ\w*|"
          r"εκτελείται|κρεμιέται|πνίγεται|χάνει τη ζωή",
    "tr": r"ölür|öldü|ölüm\w*|öldürür|öldürülür|cinayet|intihar|zehirle\w*|idam\w*|asıl\w*|"
          r"boğulur|hayatını kaybeder",
    "he": r"מת\b|מתה|מוות|הורג|נהרג|נרצח|התאבד\w*|הורעל|הוצא להורג|נתלה|טבע|שם קץ לחייו",
    "ca": r"mor|moren|mort\w*|mata|assassin\w*|suïcidi|enverina\w*|executat\w*|penjat\w*|"
          r"ofega|pereeix|traspassa",
    "gl": r"morre|morren|morte|mata|asasin\w*|suicid\w*|envenen\w*|executad\w*|aforcad\w*|"
          r"afog\w*|perece|finou",
    "eu": r"hiltzen|hil da|heriotza|hiltzen du|erail\w*|suizidio|pozoitu\w*|exekutatu\w*|"
          r"urkatu\w*|itota|zendu",
    "et": r"surra|sureb|surm\w*|tapab|tapetakse|mõrv\w*|enesetapp|mürgita\w*|hukatakse|"
          r"poodakse|upub|hukkub",
    "lt": r"miršta|mirė|mirtis|nužudo|nužudyt\w*|savižudyb\w*|apnuodyt\w*|įvykdoma|"
          r"pakariamas|nuskęsta|žūva",
    "lv": r"mirst|mira|nāve|nogalina|nogalināt\w*|pašnāvīb\w*|saindēj\w*|izpilda nāvessodu|"
          r"pakārts|noslīkst|iet bojā",
    "id": r"mati|meninggal|kematian|membunuh|dibunuh|bunuh diri|diracun\w*|dieksekusi|"
          r"digantung|tenggelam|tewas",
    "vi": r"chết|qua đời|tử vong|cái chết|giết|bị giết|tự sát|đầu độc|hành quyết|treo cổ|"
          r"chết đuối|thiệt mạng",
    "af": r"sterf|sterwe|dood|vermoor|selfmoord|vergiftig|tereggestel|opgehang|verdrink|"
          r"kom om die lewe",
    "sw": r"anakufa|kufa|kifo|anaua|kuuawa|kujiua|sumu|kunyongwa|kuzama|hupoteza maisha",
    "ja": r"死ぬ|死んだ|死亡|息を引き取|殺す|殺され|殺害|自殺|毒殺|処刑|絞首|溺死|命を落とす|絶命|斬られ",
    "zh": r"死亡|死去|死\b|杀死|杀死|殺害|谋杀|自殺|自杀|毒死|处决|處決|绞死|絞死|溺死|身亡|丧命|喪命|遇害",
    "ko": r"죽는다|죽음|사망|살해|죽인다|자살|독살|처형|교수형|익사|목숨을 잃",
    "ar": r"يموت|مات|الموت|يقتل|قتل|انتحار|سمم|أعدم|شنق|غرق|يفقد حياته",
    "fa": r"می‌میرد|مرد|مرگ|می‌کشد|کشته|خودکشی|مسموم|اعدام|به دار|غرق|جان خود را از دست",
}

GENRE = re.compile(
    r"(oper(a|e|y|n|u|ą|ę|ă|ë|s|ní|na|ni|ne)|opéra|ópera|opera|опер|опер[аиуы]|опера|"
    r"オペラ|歌剧|歌劇|오페라|אופרה|اپرا|ओपेरा|օպերա|ოპერა|οπερα|όπερα|operett|opereta|"
    r"zarzuela|singspiel|muziektheater|musical comedy|musical play|أوبرا|اوبرا|اپرا|اوپرا|"
    r"nhạc kịch|ओपेरा|اوپیرا)", re.I)

NEG = re.compile(r"^(the |a |an )?(novel|play|film|movie|book|roman|drama|dramma|commedia|"
                 r"tragedia|piece|tv|television|series|serie|serie tv|miniseries)\b", re.I)


HEAD_NOUN = re.compile(
    r"\b(?:is|est|es|è|sono|jest|je|är|er|on|ist|são|é|era|war|fue|fut)\s+"
    r"(?:a|an|une|un|una|uno|ein|eine|en|ett|um|o|os|as|il|la|le|les)\s+"
    r"([^.;]{0,80})", re.I)
NOT_OPERA = {"novella", "novel", "roman", "romance", "ballet", "ballett", "balletto",
             "play", "film", "movie", "poem", "book", "serie", "series", "tv",
             "novelle", "romanzo", "novela", "ballet-divertissement"}


def first_sentence(text):
    t = re.sub(r"\s+", " ", text).strip()
    m = re.search(r"(.{30,320}?[.!?])\s", t)
    return m.group(1) if m else t[:300]


GENRE_WORDS = (("operette", r"operett"), ("zarzuela", r"zarzuela"),
               ("singspiel", r"singspiel"), ("musical", r"musical"))


def genre_of(text):
    """Gattung aus dem Kopfsubstantiv: oper, operette, zarzuela, singspiel, musical."""
    fs = first_sentence(text)
    m = HEAD_NOUN.search(fs)
    head = (m.group(1) if m else fs)[:200].lower()
    words = re.findall(r"[\wÀ-ÿĀ-ž\u0400-\u04FF-]+", head)
    head_words = [w for w in words[:3] if w not in ("a", "an", "the", "eine", "ein", "une", "un")]
    for name, pat in GENRE_WORDS:
        if name == "musical":
            if head_words and head_words[0] == "musical":
                return "musical"
            continue
        if any(re.match(pat, w) for w in head_words):
            return name
    if is_opera(text):
        return "oper"
    low = fs.lower()
    for name, pat in GENRE_WORDS:
        if re.search(r"\b" + pat, low):
            return name
    return None


def is_opera(text):
    """Kopfsubstantiv des ersten Satzes entscheidet, nicht ein Vorkommen von 'opera'."""
    fs = first_sentence(text)
    m = HEAD_NOUN.search(fs)
    if m:
        words = re.findall(r"[\wÀ-ÿĀ-ž\u0400-\u04FF-]+", m.group(1).lower())
        if any(w.startswith("oper") for w in words[:4]):
            return True
        if any(w in NOT_OPERA or w.startswith("ballet") for w in words[:4]):
            return False
    return bool(GENRE.search(fs))

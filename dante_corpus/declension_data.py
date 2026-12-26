"""Closed classes, irregular nominals and spelling variants for `declension`.

A cell is a gender (`m`, `f`, or `c` when the form does not show it), a number (`s`, `p`, or
`x` likewise) and a person, followed by forms. After `|` come old, regional and poetic ones.
"""

def _regular(stem, old=""):
    """Closed words that inflect like adjectives in -o."""
    return f"ms {stem}o {stem}'|{old}; fs {stem}a {stem}'; mp {stem}i {stem}'; fp {stem}e {stem}'"


CLOSED = {
    # Personal pronouns. Reflexive and partitive forms take person and number from elsewhere.
    ("pronoun", "io"): "cs1 io i'|i",
    ("pronoun", "tu"): "cs2 tu|tue",
    ("pronoun", "egli"): "ms3 egli ei e'|elli el ello; mp3 eglino|elli ei e' ellino",
    ("pronoun", "ella"): "fs3 ella ell'; fp3 elle|elleno",
    ("pronoun", "noi"): "cp1 noi|no'",
    ("pronoun", "voi"): "cp2 voi|vo'",
    ("pronoun", "voialtri"): "mp2 voialtri",
    ("pronoun", "me"): "cs1 me m'|mee",
    ("pronoun", "te"): "cs2 te t'",
    ("pronoun", "lui"): "ms3 lui|lu'",
    ("pronoun", "lei"): "fs3 lei",
    ("pronoun", "loro"): "cp3 loro lor",
    ("pronoun", "esso"): "ms3 esso ess'|isso; fs3 essa ess'|issa; mp3 essi; fp3 esse",
    ("pronoun", "desso"): "ms3 desso; fs3 dessa; mp3 dessi; fp3 desse",
    ("pronoun", "mi"): "cs1 mi m' me",
    ("pronoun", "ti"): "cs2 ti t' te",
    ("pronoun", "ci"): "cp1 ci c' ce",
    ("pronoun", "vi"): "cp2 vi v' ve",
    ("pronoun", "ne"): "cx ne n'; cp1 ne n'",
    ("pronoun", "si"): "cs3 si s' se; cp3 si s' se",
    ("pronoun", "sé"): "cs3 sé sè; cp3 sé sè",
    ("pronoun", "lo"): "ms3 lo l'|il 'l",
    ("pronoun", "la"): "fs3 la l'",
    ("pronoun", "li"): "mp3 li|i l'",
    ("pronoun", "le"): "fp3 le l'; fs3 le l'",
    ("pronoun", "gli"): "ms3 gli gl'|li i; mp3 gli|li i",
    # Demonstratives
    ("pronoun", "questo"): "ms questo quest' questi|esto; fs questa quest'|esta issa; mp questi|esti; fp queste|este",
    ("pronoun", "cotesto"): "ms cotesto cotesti; fs cotesta; mp cotesti; fp coteste",
    ("pronoun", "quello"): "ms quello quel quell'|quei quelli que'; fs quella quell'; "
                           "mp quelli quei quegli que'; fp quelle quell'",
    ("pronoun", "colui"): "ms colui; fs colei; cp coloro color",
    ("pronoun", "costui"): "ms costui; fs costei; cp costoro costor",
    ("pronoun", "ciò"): "cs ciò",
    # Relatives and interrogatives; `relative pronoun` is a kind of pronoun
    ("pronoun", "che"): "cs che ch'|c' ched; cp che ch'|c' ched",
    ("pronoun", "chi"): "cs chi ch'",
    ("pronoun", "cui"): "cs cui|cu'; cp cui|cu'",
    ("pronoun", "onde"): "cs onde ond'; cp onde ond'",
    ("pronoun", "quale"): "cs quale qual; cp quali qua'|quai",
    ("pronoun", "tale"): "cs tale tal; cp tali tai",
    ("pronoun", "cotale"): "cs cotale cotal; cp cotali cotai",
    ("pronoun", "quanto"): _regular("quant"),
    ("pronoun", "chiunque"): "cs chiunque",
    ("pronoun", "qualunque"): "cs qualunque",
    ("pronoun", "quantunque"): "cx quantunque",
    # Indefinites
    ("pronoun", "altro"): "ms altro altr' altri; fs altra altr'; mp altri; fp altre",
    ("pronoun", "altrui"): "cs altrui; cp altrui",
    ("pronoun", "alcuno"): "ms alcuno alcun; fs alcuna alcun'; mp alcuni; fp alcune",
    ("pronoun", "ciascuno"): "ms ciascuno ciascun|catun chiascheduno; fs ciascuna ciascun'",
    ("pronoun", "ciascheduno"): "ms ciascheduno; fs ciascheduna",
    ("pronoun", "nessuno"): "ms nessuno nessun; fs nessuna nessun'",
    ("pronoun", "nullo"): "ms nullo null'; fs nulla null'",
    ("pronoun", "nulla"): "cs nulla null'",
    ("pronoun", "niente"): "cs niente|neente",
    ("pronoun", "ognuno"): "ms ognuno ognun; fs ognuna",
    ("pronoun", "uno"): "ms uno un; fs una un'; mp uni; fp une",
    ("pronoun", "uomo"): "ms uomo uom|omo om",
    ("pronoun", "tutto"): _regular("tutt"),
    ("pronoun", "molto"): _regular("molt"),
    ("pronoun", "tanto"): _regular("tant"),
    ("pronoun", "poco"): "ms poco; fs poca; mp pochi; fp poche",
    ("pronoun", "ambedue"): "mp ambedue|amendue 'mbedue; fp ambedue|amendue 'mbedue",
    ("pronoun", "ambo"): "mp ambo ambi; fp ambo ambe",
    # Possessives used as pronouns
    ("pronoun", "mio"): "ms mio; fs mia; mp miei; fp mie",
    ("pronoun", "tuo"): "ms tuo; fs tua; mp tuoi; fp tue",
    ("pronoun", "suo"): "ms suo; fs sua; mp suoi; fp sue",
    ("pronoun", "nostro"): _regular("nostr"),
    ("pronoun", "vostro"): _regular("vostr"),
    # Articles
    ("article", "il"): "ms il lo l' 'l|el l; fs la l'; mp i gli gl'|li l'; fp le l'",
    ("article", "uno"): "ms un uno; fs una un'",
    # Numerals; only `uno` shows gender
    ("numeral", "uno"): "ms uno un; fs una un'",
    ("numeral", "due"): "cp due du'|duo",
    ("numeral", "tre"): "cp tre|trei tree",
    ("numeral", "cinque"): "cp cinque cinqu'",
    ("numeral", "dieci"): "cp dieci|diece",
    ("numeral", "cento"): "cp cento cent'",
    ("numeral", "duecento"): "cp duecento|dugento",
    ("numeral", "cinquecento"): "cp cinquecento cinquecent'",
    ("numeral", "mille"): "cp mille mill'|milia",
    ("numeral", "millecento"): "cp millecento millecent'",
    ("numeral", "quattromila"): "cp quattromila|quattromilia",
    ("numeral", "cinquemila"): "cp cinquemila|cinquemilia",
    ("numeral", "seimila"): "cp seimila|semilia",
    **{("numeral", n): f"cp {n}" for n in (
        "quattro sei sette otto nove undici dodici quindici ventidue ventiquattro venticinque trenta "
        "cinquanta sessanta trecento novecento").split()},
}


def _table(text):
    """`lemma: variants | lemma: variants` -> dict."""
    rows = (row.partition(":") for row in text.replace("\n", "|").split("|") if row.strip())
    return {lemma.strip(): variants.strip() for lemma, _, variants in rows}


def _contractions():
    """form -> ((parts, tags, gender, number, person), ...). A form may have several readings."""
    found = {}

    def add(form, parts, tags, gender="", number="", person=""):
        found.setdefault(form, []).append((parts, tags, gender, number, person))

    for parts, forms in {
        "a+il": "al allo all'; a' ai agli; alla all'; alle", "da+il": "dal dallo dall'; da' dai dagli; dalla dall'; dalle",
        "di+il": "del dello dell'; de' dei degli; della dell'; delle",
        "in+il": "nel nello nell'; ne' nei negli; nella nell'; nelle",
        "su+il": "sul sullo sull'; su' sui sugli; sulla sull'; sulle", "con+il": "col collo; co' coi; colla; colle",
        "per+il": "pel; pei pe'",
    }.items():
        groups = (forms + ";;;").split(";")[:4]
        for (gender, number), group in zip((("m.", "sg."), ("m.", "pl."), ("f.", "sg."), ("f.", "pl.")), groups):
            for form in group.split():
                add(form, parts, "preposition+article", gender, number)
    for first, person, number in (("mi", "1", "sg."), ("ti", "2", "sg."), ("si", "3", ""), ("ci", "1", "pl."),
                                  ("vi", "2", "pl.")):
        for form in (first[0] + "ene", first[0] + "en", first[0] + "en'"):
            add(form, first + "+ne", "pronoun+pronoun", "", number, person)
    for form in ("gliene", "glien'", "glien"):
        add(form, "gli+ne", "pronoun+pronoun")
    for form in ("glielo", "gliel", "gliel'"):
        add(form, "gli+lo", "pronoun+pronoun")
    add("nel", "ne+lo", "pronoun+pronoun")
    for form, parts, number, person in (("meco", "me+con", "sg.", "1"), ("teco", "te+con", "sg.", "2"),
                                        ("seco", "sé+con", "", "3"), ("sego", "sé+con", "", "3"),
                                        ("nosco", "noi+con", "pl.", "1"), ("vosco", "voi+con", "pl.", "2")):
        add(form, parts, "pronoun+preposition", "", number, person)
    add("nol", "non+lo", "adverb+pronoun", "m.", "sg.", "3")
    add("lunghesso", "lungo+esso", "preposition+pronoun", "m.", "sg.", "3")
    return {form: tuple(rows) for form, rows in found.items()}


CONTRACTIONS = _contractions()

# lemma: (degree, the adjective it belongs to)
COMPARISON = {
    "maggiore": ("comparative", "grande"), "minore": ("comparative", "piccolo"),
    "migliore": ("comparative", "buono"), "peggiore": ("comparative", "cattivo"),
    "massimo": ("superlative", "grande"), "minimo": ("superlative", "piccolo"),
    "ottimo": ("superlative", "buono"), "pessimo": ("superlative", "cattivo"),
    "sommo": ("superlative", "alto"), "supremo": ("superlative", "alto"), "infimo": ("superlative", "basso"),
}

# --- Nouns -------------------------------------------------------------------------

# Genders the ending does not give. Default: -a, -tà, -tù, -ione, -trice, -tudine feminine, the rest masculine.
FEMININE = frozenset("""
alpe ape arte ave carne cervice chiave classe coltre compage corte croce dimane dote effige epe estate face fame febbre
fede fenice foce forbice fornace frode fronte fune gente grandine gregge gru iernotte imagine immagine incude iride
legge lepre lite luce madre mane mano melode mente merce mercede moglie morte naiade nave neve noce notte nube
parete parte pece pelle pendice plebe polvere posse prece progenie prole pulce quiete radice rene rete rupe salute sede
semente sepe serpe sete sette siepe sorte specie speme spene sponsalizie torre trave valle vece vergine veste vite
vocale voce volpe eclissi consonante lente mole scure strage tosse vigile arme ambage caligine canzone cornice epa
force naiade nutrice pace iri damma lode tenzone
""".split())
MASCULINE = frozenset("""
agricola archimandrita artista atleta barba citarista clima collega disopra dramma duca enigma eresiarca geometra
idioma idolatra ipocrita legista omicida papa paricida patriarca perizoma pianeta pirata poema poeta problema profeta
salmista scisma scriba sofisma sofista campione padiglione arcione bastone scorpione leone falcone ladrone sermone
sprone sabbione scaglione moscone timone testimone troncone bordone barone pedone ghiottone corone bozzacchione
ronchione unghione polmone vallone montone puntone grifone guiglielmone lione girone groppone cappone padrone
demone carbone scheggione bastione quia settentrione
""".split())
BOTH_GENDERS = frozenset("""
amante barba calle carcere cenere consorte emme fante fine folgore fonte nipote palude parente profeta rede seguace tema vice
""".split())

# Stems in -c and -g whose plural is soft, and stems in -ic whose plural is hard.
SOFT = frozenset("grec porc amic nemic nimic cherc".split())
HARD = frozenset("antic fic caric lombric".split())

# Masculine nouns with a feminine plural in -a (beside or instead of -i), and old plurals in -ora.
PLURAL_A = frozenset("""
anello braccio calcagno castello ciglio corno cuoio dito foro fondamento ginocchio grido labbro lenzuolo letto membro
migliaio miglio muro osso peccato riso sacco strido uovo vestigio orecchio filo fuso prato mulino
""".split())
PLURAL_ORA = frozenset("ramo campo tempo fuoco luogo borgo corpo prato".split())

# Paradigms that replace the regular one.
NOUNS = {
    "uomo": "ms uomo|omo om; mp uomini|omini",
    "dio": "ms dio|iddio deo; mp dei dii",
    "bue": "ms bue|bo; mp buoi",
    "re": "ms re|rege; mp re|regi",
    "ala": "fs ala|ale; fp ali ale",
    "arma": "fs arma|arme; fp armi|arme",
    "moglie": "fs moglie|mogliera moglier; fp mogli",
    "mano": "fs mano|man; fp mani man|mane",
    "gru": "fs gru|grue; fp gru|grue; mp gru",
    "dì": "ms dì|die di; mp dì",
    "nozze": "fp nozze",
    "sette": "ms sette",
    "mille": "mp mila|milia",
    "beatitudo": "fs beatitudo",
    # Collectives with a plural in -a
    "legna": "fs legna; fp legne legna",
    "frutta": "fs frutta; fp frutte|frutta",
    "minugia": "fs minugia; fp minugia",
    "pugna": "fs pugna; fp pugne|pugna",
    # Letters and words mentioned as words
    "P": "ms p; mp p",
    "omega": "ms omega; fs omega|o",
    "issa": "ms issa",
    "perché": "ms perché|'mperché",
    # Latin
    "antomata": "mp antomata",
    "dapis": "fp dape",
    "iaculus": "mp iaculi",
    "ius": "mp iura",
}

# Nouns for persons in -o whose feminine in -a is filed under the same lemma.
WITH_FEMININE = frozenset("ebreo persiano primo rodopeo romano sabino servo uno".split())

ADJECTIVES = {
    "quello": "ms quel quello quell'; fs quella quell'; mp quei quelli quegli|que'; fp quelle quell'",
    "questo": "ms questo quest'|esto est'; fs questa quest'|esta est' sta; mp questi|esti; fp queste|este",
    "bello": "ms bello bel bell'; fs bella bell'; mp belli bei begli|be'; fp belle",
    "santo": "ms santo san sant'; fs santa sant'; mp santi; fp sante",
    "grande": "ms grande gran grand'; fs grande gran grand'; mp grandi|gran; fp grandi|gran",
    "uno": "ms uno un; fs una un'",
    "mio": "ms mio|mi'; fs mia|mi'; mp miei|mie' mei mia; fp mie",
    "tuo": "ms tuo|tu'; fs tua; mp tuoi|tuo' tui; fp tue",
    "suo": "ms suo|su'; fs sua; mp suoi|suo' sui; fp sue",
    "loro": "cx loro lor",
    "altrui": "cx altrui",
    "che": "cx che ch'",
    "meno": "cx meno men",
    "ogni": "ms ogni|ogne; fs ogni|ogne",
    "ambo": "mp ambo ambi; fp ambo ambe",
    "ambedue": "mp ambedue|amendue ambedui; fp ambedue|amendue",
    "entrambi": "mp entrambi|intrambi intrambo; fp entrambe|intrambe",
}

# Other spellings, and related words filed under the same lemma. `orecchia/f` has a gender of its
# own; `ms:erro` is a single form. Each was read in its verse.
NOUN_VARIANTS = _table("""
aforismo: amforismo | agnello: agno | albero: arbore | anima: alma | articolare: articulare | assenzio: assenzo
avversario: avversaro | baccaliere: baccialiere | battesimo: battesmo | biasimo: biasmo | brago: braco
calcagno: fp:calcagne | camicia: camiscia | caos: ms:caosso | capo: ms:co | carcere: carcare | carico: carco
casa: fs:ca | centesimo: centesmo | ceraste: mp:ceraste | cherico: cherco | chiodo: chiovo
circonferenza: circunferenza | cocolla: coculla | commedia: comedia | commento: comento | conoscenza: canoscenza
conseguenza: consequenza | consistorio: consistoro | contraddizione: contradizione | contrario: contraro
contrasto: contasto | costume: costuma/f | cristianesimo: cristianesmo | crocifisso: crucifisso | culto: colto
cuore: core | damma: dama | delfino: dalfino | denaro: danaro | desiderare: disiare | desiderio: disio disire disiro
dimora: dimoro/m | dire: dicere | diritto: dritto | diseguaglianza: disagguaglianza | dispetto: dispitto
distruttore: distruggitore | domanda: dimanda | domandare: dimandare | dote: dota | drago: draco | dubitare: dubbiare
edera: ellera | edificio: dificio | emisfero: emisperio | entrare: intrare | entrata: intrata | errore: ms:erro
esecutore: essecutore | esempio: essempro essemplo | esemplare: essemplare | esercito: essercito | esilio: essilio
esordio: fp:essordia | esordire: essordire | estate: state | estremo: stremo | etere: ms:etera | eternità: etternità
eterno: etterno | etiope: etiopo | facoltà: facultà | falsatore: falsadore | fato: fp:fata | familiare: famigliare | fede: fs:fé
ferita: feruta | fiammeggiare: ms:fiammeggiarsi | fico: figo | fiele: fele felle | fiera: fera | figlio: filio ms:fi'
figliuolo: figluolo ms:figliuole | finestra: fenestra | frate: ms:fra | frode: froda | fruire: ms:frui
fulgore: folgore | fumo: fummo | fuoco: foco | galeotto: galeoto | galoppo: gualoppo | gerarchia: gerarcia
ginocchio: fp:ginocchie | giovinetto: giovanetto | giudizio: giudicio | gorgo: gurge | grandine: fs:grando
idolatra: ms:idolatre | idropisia: fs:idropesì | immaginare: maginare imaginare | immagine: imagine image imago
imperatore: imperadore | imperatrice: imperadrice | impero: imperio | incaricato: incarcato | incarico: incarco
inchiostro: incostro | indiano: indo | ingiuria: ingiura | inglese: inghilese | inverno: verno | invidia: inveggia
ipocrisia: ipocresia | iride: iri | istanza: instanza | lacrima: lagrima | ladro: ladrone | lago: laco | lampada: lampa
lavoro: labore laboro | lebbra: fs:lebbre | leoncello: lioncello | lepre: lievre | liuto: leuto
lode: loda lodo/m laude | lumaca: lumaccia | luogo: loco | madre: matre | maestro: mastro | maledetto: maladetto
maledizione: maladizione | mantovano: mantoano | marinaio: marinaro | martirio: martiro | materia: matera
meglio: ms:me' | membro: fp:membre | meraviglia: maraviglia | mercede: fs:mercé | meriggio: merigge | merito: merto
messaggero: messaggiere | mestiere: ms:mestieri | miele: mele | milanese: melanese | millesimo: millesmo
mulino: molino | muovere: movere | necessario: ns:necesse | nego: niego | nemica: nimica | nemico: nimico
nipote: nepote | nobiltà: nobilità | nocchiere: nocchiero | nominare: nomare | nonpotere: nonpodere | nuora: fs:nuro
nutrimento: nodrimento | nuvola: nuvolo/m | obbedire: ubidire | offesa: offensa | oggetto: obietto
ombelico: umbilico | onoranza: onranza orranza | opera: ovra opra | opinione: oppinione | ora: fs:or
orecchio: orecchia/f | orizzonte: orizzonta ms:orizzòn | padovano: padoano | padre: patre | paganesimo: paganesmo | pania: fp:pane
parvulo: parvolo | patrizio: patricio | pellegrino: peregrino pelegrino | pentire: pentere | pericolo: periclo
persiano: mp:perse | pestilenza: pestilenzia | pianeta: pianeto | piede: ms:piè ms:pè mp:piè mp:pii | pigna: pina
pioggia: piova ploia | pittore: pintore | piviere: pioviere | podestà: potestà | poesia: fs:poesì | polvere: polve
pomo: pome | preghiera: prieghiera | prego: priego preco | prigione: pregione | privato: privado | prova: pruova
provvedere: provedere | provvedimento: provedimento | provvidenza: provedenza | punta: ponta | questione: quistione
rede: reda | reggia: regge | regina: reina | retro: rietro | ribrezzo: riprezzo | riviera: rivera | rovina: ruina
rumore: romore | ruota: rota | santo: ms:san | sapere: savere | saraceno: saracino | scala: scalea
sciagurato: sciaurato | scienza: scienzia | scirocco: scilocco | scuola: scola | scuriata: scuriada
sede: mp:sedi | secchio: secchione | segreto: secreto | semicircolo: semicirculo | sentenza: sentenzia | sentiero: sentero
sepolcro: sepulcro | sepoltura: sepultura | sermone: ms:sermo | sfera: spera
signore: segnore ms:segnorso | signoria: segnoria | sillogismo: silogismo | soggetto: suggetto
somiglianza: simiglianza | soprannome: sopranome | sospettare: sospecciare | sospicione: sospeccione
sostanza: sustanza sustanzia | soverchio: soperchio | spagnolo: spano | specchio: speglio | specie: spezie fs:spece
spirito: spirto | spola: spuola | stile: stilo | striglia: stregghia | storno: stornello | succo: suco | suocero: socero | suonare: sonare
teglia: tegghia | tempio: templo | tenzone: tencione | ternario: ternaro | terremoto: tremoto | timone: temone
travaglio: travaglia/f | trionfo: triunfo | tregua: triegua | tristizia: trestizia | tuonare: tonare | tuono: truono trono
ufficio: offizio officio | umiltà: umilità | umore: omore | uopo: ms:uo' | valle: vallea | vangelo: vangelio
vaso: ms:vas | veicolo: veiculo | veneziano: viniziano | verme: vermo | vespro: vespero | veste: vesta
uno: ms:un | vestigio: fp:vestigge fp:vestige | vimine: vime | vincolo: vinco | virtù: vertù | volere: ms:velle | vuoto: voto
zampogna: sampogna | zolfo: solfo
""")

ADJECTIVE_VARIANTS = _table("""
abbruciato: abbrusciato | acuto: aguto | adorno: addorno | agro: acro | alpestre: alpestro | altro: ms:'altro
apostolico: appostolico | assolto: ascolto | benedetto: benedicto | bollente: bogliente | breve: brieve | brullo: brollo
bucolico: buccolico | buono: bono | canicolare: caniculare | caricato: carcato | carico: carco | cattolico: catolico
centesimo: centesmo | circolare: circulare | circolato: circulato | circoscritto: circunscritto
circospetto: circunspetto | circostante: circunstante | commesso: commiso | commosso: commoto | consorte: consorto
contrario: contraro | coperto: coverto | crocifisso: crucifisso | debole: debile | descritto: descripto
desiderante: disiante | desiderato: disiato | desideroso: disioso | diritto: dritto | disgiunto: digiunto
distribuito: distributo | divo: dio | dubbio: dubio | esausto: essausto | estremo: stremo | eterno: etterno etternale
femminile: feminino | fiero: fero | fisso: fiso | fosco: fusco | frodolento: frodolente | giovinetto: giovanetto
immaginato: imaginato | inanellato: innanellato | libero: ms:liber' | lieve: leve | maculato: macolato
maggiore: ms:maggio fs:maggio mp:maggi | magro: macro | maledetto: maladetto | mantovano: mantoano | medesimo: medesmo
meraviglioso: maraviglioso | millesimo: millesmo | moltiplicato: multiplicato | nascosto: nascoso
necessario: cs:necesse | nemico: nimico | nero: negro nigro | nessuno: neuno | nudo: ignudo | nuovo: novo
obbediente: ubidente | obliquo: oblico | offeso: offenso | onorato: onrato | opposto: opposito | padovano: padoano
pallido: palido | parallelo: paralello | pari: paro ms:pare | pellegrino: peregrino | piccolo: picciolo
previsto: previso | provveduto: proveduto | quieto: queto | quotidiano: cotidiano | rimasto: rimaso
rotondo: ritondo | saporoso: savoroso | saraceno: saracino | schivo: schifo | scoperto: scoverto | segreto: secreto
sepolto: sepulto | siciliano: ciciliano | sicuro: securo | silvestre: silvestro | singolare: singulare
soggetto: suggetto | sollecito: solicito | somigliante: simigliante | sorpreso: sorpriso | sorto: surto
sospettoso: sospeccioso | sostanziale: sustanziale | sovrapposto: sovraposto | speciale: speziale
spirituale: spiritale | stesso: ms:stessi | subitaneo: subitano | sublime: soblime | succinto: soccinto
supremo: suppremo | terrestre: terrestro | traslato: translato | trionfale: triunfale | trionfante: triunfante
turpe: turpo | tutto: tuto toto | uguale: iguale equale | vagabondo: vagabundo | vario: varo | velenoso: venenoso
vuoto: voto
""")

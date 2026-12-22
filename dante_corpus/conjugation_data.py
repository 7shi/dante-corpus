"""Irregular verbs for `conjugation`.

Each line gives an infinitive and only what its class does not predict. Compounds
(`contenere`) inherit the line of the simple verb. Values after "|" are old.

    B  stem(s) of unstressed endings        T  stressed stem(s) of 2s and 3s present
    1  present 1s; 3p and the subjunctive follow it
    S  present subjunctive stem(s)          I  stem + theme vowel of the imperfect
    R  strong remote past stem(s)           P  participle(s)
    F  future and conditional stem(s)       X  single forms, mood+tense+person:form
"""

_IRREGULAR = """
essere B=|ess T=|ess 1=sono|so S=si I=|esse R=|fu P=stato|suto,essuto F=sar|sarr X=iP2s:sei|se',se,sie,siei iP3s:è|èe,este,est,ène iP1p:siamo|semo,sono iP2p:siete|sete,siate iP3p:sono|enno,èn,en,so' iI1s:ero,era iI2s:eri iI3s:era iI1p:eravamo|eramo iI2p:eravate|erate iI3p:erano iR1s:fui|fu' iR2s:fosti|fusti iR3s:fu|fue,fo,fune iR1p:fummo iR2p:foste|fuste iR3p:furono|furo,fuorono,fuoro,fuor,foro iF3s:sarà|fia,fie,fì iF3p:saranno|fiano,fieno,fiero cP1s:sarei|fora cP3s:sarebbe|fora cP3p:sarebbero|forano sP1s:sia|sie sP2s:sia|sie,sii sP3s:sia|sie,sie' sP3p:siano|sieno sI1s:fossi|fosse,fussi sI2s:fossi|fosse,fussi sI3s:fosse|fossi,fusse sI1p:fossimo|fussimo sI2p:foste|fuste sI3p:fossero|fossono,fussero mP2s:sii|sie,sia mP2p:siate g:essendo|sendo
avere T=|av 1=ho|abbo,aggio S=abbi|aggi,ai R=ebb P=avuto|auto F=avr|arr,aver X=iP2s:hai|ha' iP3s:ha|have,ave,àe iP1p:abbiamo|avemo iP3p:hanno|anno mP2s:abbi|aggi mP2p:abbiate|aggiate
fare B=fac 1=faccio|fo S=facci R=fec|fer P=fatto F=far I=face X=n:fare|facere g:facendo|faccendo pFsm:|fatturo iF3s:farà|fara iP2s:fai|faci,fa' iP3s:fa|face,fane iP1p:facciamo|facemo iP2p:fate|facete iP3p:fanno|faceno iR1s:feci|fei,fe',fe iR2s:facesti|festi iR3s:fece|fè,feo,fee,fe,fe',fene iR1p:facemmo|femmo iR2p:faceste|feste iR3p:fecero|fenno,fero,feron,ferono sI1s:facessi|fessi,fesse sI2s:facessi|fessi sI3s:facesse|fesse sI3p:facessero|fessero mP2s:fa'|fa,fai mP2p:fate
dare B=|d T=|d 1=do S=di|de I=de R=died|dett P=dato F=dar X=iP2s:dai|da' iP3s:dà|dae iP1p:diamo iP2p:date iP3p:danno iR1s:diedi|dei,die' iR3s:diede|diè,die,dè,die',diene iR3p:diedero|dierono,dierno,dienno,diero,diedeno iI1s:davo,dava iI2s:davi iI3s:dava iI1p:davamo iI2p:davate iI3p:davano sP3p:diano|dieno,deano sP3s:dia|dea mP2s:da'|dà,dai mP2p:date g:dando
stare B=|st T=|st 1=sto S=sti|ste I=ste R=stett|stied P=stato F=star X=iP2s:stai|sta' iP3s:sta|stae iP1p:stiamo iP2p:state iP3p:stanno iI1s:stavo,stava iI2s:stavi iI3s:stava iI1p:stavamo iI2p:stavate iI3p:stavano sP3p:stiano|stieno,steano sP3s:stia|stea mP2s:sta'|sta,stai mP2p:state g:stando
andare T=vad 1=vado|vo S=vad F=andr|ander X=iP2s:vai|va' iP3s:va|vae,vane iP3p:vanno|vonno sP2s:vada|andi mP2s:va'|va,vai
dire B=dic 1=dico I=dice R=diss P=detto|ditto F=dir|dicer X=n:dire|dicere iP2s:dici|di',die iP2p:dite|dicete mP2s:di'|dì,dici mP2p:dite|dicete
sapere 1=so|saccio S=sappi R=sepp F=sapr|savr P=saputo I=sape|save X=iP2s:sai|sa' iP3s:sa|sape iP1p:sappiamo|sapemo iP3p:sanno mP2s:sappi|sappie sP2s:sappia|sappi,sappie mP2p:sappiate g:sapendo|sappiendo
potere 1=posso S=poss R=|pott F=potr|por,porr P=potuto|possuto T=puo,puot|pot,pot X=iP2s:puoi|puo',puoti iP3s:può|puote,pote,pò,puo' iP1p:possiamo|potemo iP3p:possono|ponno iR3s:potè|pote,poteo sP2s:possa|possi,posse g:potendo|possendo
volere 1=voglio|vo',vo S=vogli R=voll|vols F=vorr P=voluto|vogliuto T=vuol|vol X=iP2s:vuoi|vuo',vuogli,vuoli,vuo iP3s:vuole|vole,vuo' iP3p:vogliono sP2s:voglia|vogli,vuoli mP2s:vogli mP2p:vogliate
dovere 1=devo,debbo|deggio S=debb,dev|debbi,deggi F=dovr P=dovuto T=dev|deb X=iP2s:devi|dei,de',debbi iP3s:deve|dee,de',debbe iP1p:dobbiamo|dovemo,dobbiam iP3p:devono,debbono|deono,denno,dienno,deggiono sP1p:dobbiamo sP2p:dobbiate
vedere 1=vedo|veggio,veggo R=vid|vidd P=visto,veduto|viso F=vedr X=iP2s:vedi|vei,ve',veggi iP1p:vediamo|veggiamo,vedemo sP2p:vediate|veggiate sP1p:vediamo|veggiamo sP2s:veda|veggi mP2s:vedi|ve' g:vedendo|veggendo iR2s:vedesti|vedestu,vedestù
provvedere 1=provvedo|provveggio R=provvid P=provvisto,provveduto
sedere 1=siedo,seggo|seggio T=sied|sid P=seduto X=g:sedendo|seggendo
possedere 1=possiedo,posseggo|posseggio T=possied P=posseduto
venire 1=vengo|vegno T=vien|ven R=venn P=venuto F=verr X=iR3s:venne|venette iP3p:vengono|vegnono g:venendo|vegnendo iP1p:veniamo|vegnamo
tenere 1=tengo|tegno T=tien|ten R=tenn P=tenuto F=terr
rimanere 1=rimango|rimagno R=rimas P=rimasto|rimaso F=rimarr
permanere 1=permango R=permas P=permaso F=permarr
porre B=pon 1=pongo|pogno R=pos|puos P=posto F=porr|ponerr,por X=n:porre|ponere
trarre B=tra|tragg,tra T=tra|tragg 1=traggo|traio I=trae R=trass|tra P=tratto F=trarr X=iI3p:traevano|traeno n:trarre|traere,traggere iP2s:trai|traggi iP3s:trae|tragge,tragg iP1p:traiamo|traemo iP3p:traggono sP3s:tragga|traggia mP2s:trai|tra' iR3s:trasse|traeo
durre B=duc 1=duco R=duss P=dotto|dutto,dutto F=durr X=n:durre|ducere,dure iP2s:duci|dui iR3s:dusse|duce
bere B=bev|be 1=bevo|beo T=bev|be R=bevv,bev|bebb P=bevuto F=berr|bever,ber X=n:bere|bevere
udire B=ud T=od|aud 1=odo|audo S=od F=udr,udir|udir X=iR1s:udii|audivi,udi' iR3s:udì|udie iP2s:odi|udi'
uscire T=esc|usc 1=esco S=esc|usc X=sP1p:usciamo
riuscire T=riesc 1=riesco S=riesc
salire 1=salgo|saglio,salo S=salg|sagli,sal I=sali|sala X=iP3s:sale|sal,saglie
morire T=muor|mor 1=muoio|moro S=muoi|mor,moi P=morto F=morr,morir|morr X=iP3p:muoiono|moiono,morono sP3p:muoiano|moiano iR3s:morì|morio
parere 1=paio|pargo R=parv|pars P=parso|paruto F=parr X=iP3p:paiono|pareno sP3p:paiano
apparire 1=appaio,apparisco R=apparv|appars P=apparso|apparito X=iP3p:appaiono iP3s:appare|appar
comparire 1=compaio R=comparv P=comparso
sparire 1=sparisco R=|sparv P=sparito
valere 1=valgo|vaglio R=vals P=valso|valuto F=varr
calere R=cals P=caluto F=carr
dolere T=duol|dol 1=dolgo|doglio R=dols P=doluto F=dorr X=iR3s:dolse|dolve sP1p:doliamo|dogliamo
solere T=suol|sol 1=soglio|suolo R=|sols P=solito|soluto X=iP1s:soglio|suolo iP2s:suoli|suogli iP3p:sogliono iP1p:sogliamo|solemo sP2s:soglia|suoli
silere B=sil
cogliere 1=colgo|coglio R=cols P=colto F=coglier|corr X=mP2s:cogli|co' n:cogliere|corre
sciogliere 1=sciolgo|scioglio R=sciols P=sciolto X=n:sciogliere|sciorre
scegliere 1=scelgo|sceglio R=scels P=scelto
togliere 1=tolgo|toglio,tollo R=tols P=tolto F=toglier|torr X=n:togliere|torre,tollere iP2s:togli|to',toi iP3s:toglie|tolle mP2s:togli|to',te',tolli
giacere 1=giaccio R=giacqu P=giaciuto
piacere 1=piaccio R=piacqu P=piaciuto
tacere 1=taccio R=tacqu P=taciuto
nuocere B=nuoc|noc 1=nuoccio|noccio,nuoco R=nocqu P=nociuto|nuociuto
cuocere B=cuoc|coc 1=cuocio|cuoco,coco R=coss P=cotto
licere T=|lec P=lecito|licito
soffolcere X=iP3s:soffolce|soffolge P=soffolto
lucere R=luss P=|luciuto S=luc
vincere R=vins P=vinto
torcere R=tors P=torto|torso S=torc|torz X=iR3s:torse|torce
mescere P=mesciuto|misto
nascere R=nacqu P=nato
pascere P=pasciuto|pasto
crescere R=crebb P=cresciuto
conoscere R=conobb P=conosciuto
cadere 1=cado|caggio R=cadd P=caduto F=cadr X=g:cadendo|caggendo
radere R=ras P=raso
suadere R=suas P=suaso
invadere R=invas P=invaso
cedere R=|cess P=ceduto|cesso
succedere R=success P=successo
concedere R=concess P=concesso|conceduto
fiedere 1=fiedo|feggio B=fied|fed,fied
chiedere 1=chiedo|chieggio,cheggio,chero,chieggo R=chies P=chiesto X=iP3s:chiede|chere g:chiedendo|cheggendo sP3s:chieda|cheggia,chegge
richiedere 1=richiedo|richieggio,richeggio R=richies P=richiesto|richesto X=sP3s:richieda|richeggia,richegge
riedere 1=riedo|reggio X=iP2s:riedi|regge,reggi iR3s:riedè|redì
credere R=|cres P=creduto|creso
cidere R=cis P=ciso
ridere R=ris P=riso
sidere R=sis P=siso
dividere R=divis P=diviso
quidere R=quis P=quiso
cendere R=ces P=ceso
scendere R=sces P=sceso
fendere P=fesso|fenduto R=|fess,fes
offendere R=offes P=offeso|offenso
difendere R=difes P=difeso|difensato
spendere R=spes P=speso
pendere R=|pes P=penduto
appendere R=appes P=appeso
sospendere R=sospes P=sospeso
splendere R=|splens P=|splenduto
rendere R=res P=reso|renduto
prendere R=pres|pris P=preso|priso
tendere R=tes P=teso|tento
vendere P=venduto
prandere P=pranso R=prans
scindere P=scisso R=sciss
spandere P=spanto|spaso,spanduto R=|spas
ascondere R=ascos P=ascoso|ascosto
nascondere R=nascos P=nascosto|nascoso
fondere R=fus P=fuso|fonduto
rispondere R=rispos|rispuos P=risposto|risposo
corrispondere R=corrispos P=corrisposto
tondere R=|tos P=|tonduto
godere T=god|gaud F=godr|goder P=goduto
rodere R=ros P=roso
ardere R=ars P=arso
perdere R=pers P=perso,perduto
mordere R=mors P=morso
chiudere R=chius P=chiuso
cludere R=clus|chius P=cluso|chiuso B=clud|chiud
ludere R=lus P=luso
trudere R=trus P=truso
plaudere R=plaus P=plauso
leggere R=less P=letto
reggere R=ress P=retto
figgere R=fiss P=fitto|fisso
figere R=fiss P=fisso|fitto
affiggere R=affiss P=affisso|affitto B=affigg|affig
friggere R=friss P=fritto
struggere R=struss P=strutto
negligere R=negless P=negletto
erigere R=eress P=eretto
dirigere R=diress P=diretto
volgere R=vols P=volto B=volg|volv
dulgere R=duls P=dulto
fulgere R=fuls P=|fulto
piangere R=pians P=pianto
frangere R=frans P=franto
tangere P=|tatto
cingere R=cins P=cinto
fingere R=fins P=finto
pingere R=pins P=pinto
spingere R=spins P=spinto
stringere R=strins P=stretto|strinto
tingere R=tins P=tinto
vingere R=vins P=vinto
ungere R=uns P=unto
giungere R=giuns P=giunto
mungere R=muns P=munto
pungere R=puns|pins P=punto
spargere R=spars P=sparso|sparto,sperso
ergere R=ers P=erto
mergere R=mers P=merso
spergere R=spers P=sperso
tergere R=ters P=terso
porgere R=pors P=porto
scorgere R=scors P=scorto
accorgere R=accors P=accorto
sorgere R=sors P=sorto
surgere R=surs P=surto
correggere R=corress P=corretto
empiere R=|empi P=empiuto|empito X=iR3s:empiè,empì|empieo
compiere P=compiuto|compito X=iR3s:compì|compiè
empire 1=empio T=empi
vellere R=vels|vuls P=velto|vulso
pellere R=puls P=pulso
eccellere P=eccelso R=eccels
premere R=|press P=premuto
primere R=press P=presso
redimere R=redens P=redento
promere P=promto
temere R=|tems P=temuto
sumere R=suns P=sunto S=sum|summ
spegnere 1=spengo|spegno R=spens P=spento
cernere R=|cers P=cernuto
capere S=cap|cappi 1=capo|cappio P=|caputo,catto
rompere R=rupp P=rotto
correre R=cors P=corso F=correr|corr
aprire R=|apers P=aperto T=apr|aper,apri
coprire R=|copers P=coperto T=copr|cuopr,copri
covrire P=coverto R=|covers
sonare T=suon|son
requiescere R=|requiev
restare X=iP3p:restano|restanno
scoprire R=|scopers P=scoperto T=scopr|scuopr
offrire R=|offers P=offerto|offerso T=offr|offer
soffrire R=|soffers P=sofferto T=soffr|soffer X=iP3s:soffre|soffera,soffere
ferire 1=ferisco|fiero T=|fier,fer P=ferito|feruto
percuotere B=percuot|percot R=percoss P=percosso
scuotere B=scuot|scot R=scoss P=scosso
vertere R=vers P=verso
sistere P=sistito
mettere R=mis|mess P=messo|miso
flettere R=fless P=flesso
stinguere R=stins P=stinto X=sP2s:stingua|stinghe
linquere P=|litto
scrivere R=scriss P=scritto|scripto
vivere R=viss P=vissuto|vivuto F=vivr|viver
solvere R=|sols P=solto|soluto,solvuto
risolvere P=risolto|risoluto R=risols
piovere R=piovv P=piovuto
muovere B=muov|mov R=moss P=mosso|moto
movere R=moss P=mosso|moto
ricevere P=ricevuto R=ricev|recep X=iP3s:riceve|recepe
ire 1= T= S= X=n:ire iP2p:ite mP2p:ite iR3p:irono|iro
gire 1= T= S= P=gito X=iI1s:givo,giva|givi
dormire 1=dormo
partire 1=parto
sentire 1=sento R=|sens
servire 1=servo
seguire 1=seguo|sieguo T=segu|siegu X=iR3s:seguì|seguette
fuggire 1=fuggo S=fugg|fuggi F=fuggir|fugger
vestire 1=vesto
bollire 1=bollo
cucire 1=cucio|cuscio
sdrucire 1=sdrucio,sdrucisco|sdruscio
mentire 1=mento
patire 1=patisco|pato P=patito|passo X=pFpm:|passuri
offerire T=offer P=offerto R=|offers
seppellire P=sepolto,seppellito
esaudire 1=esaudisco|esaudo
digredire P=|digresso
tossire 1=tosso
convertire 1=converto|converto T=convert R=convers P=convertito|converso
divertire 1=diverto
pentire 1=pento P=pentito|pentuto
inghiottire 1=inghiotto
struire P=struito|strutto
concepire 1=concepisco|concipio P=concepito|concetto F=concepir|conceper
consumare R=|consuns P=consumato|consunto
rapire P=rapito|ratto
proferire 1=proferisco R=|profers P=proferito|proferto
menare F=|merr
misurare F=|misurr
tremare T=trem|triem
pregare 1=prego|priego,preco T=preg|prieg
scuoiare B=scuoi|scoi
tradire T=|trad S=tradisc|trad
comburere P=combusto R=combuss B=combur
contessere P=contesto|contessuto
intessere P=intessuto|intesto
tessere P=tessuto|testo
scernere P=|scernuto
assistere P=assistito
esistere P=esistito
giocare T=giuoc|gioc
suonare B=suon|son
tuonare B=tuon|ton
mostrare F=|mosterr
trovare T=trov|truov
provare T=prov|pruov
negare T=neg|nieg
levare T=lev|liev
"""

IRREGULAR = {}
for _line in _IRREGULAR.strip().splitlines():
    _name, *_parts = _line.split(" ")
    _entry, _key = {}, None
    for _part in _parts:
        if "=" in _part and _part.index("=") == 1:
            _key, _value = _part.split("=", 1)
            _entry[_key] = _value
        else:
            _entry[_key] += " " + _part
    IRREGULAR[_name] = _entry

# Regular verbs that only look like compounds (destare is not de + stare), and
# simple verbs too short to be recognized inside another.
NOT_COMPOUND = frozenset("ardire circondare comandare constare costare destare distare mandare scostare sostare prestare contrastare".split())
SIMPLE_ONLY = frozenset("ire gire bere".split())

# Other infinitives filed under one lemma (README, "One lemma per word").
VARIANTS = {
    "addolcire": "addolciare",
    "abbellire": "abbellare",
    "apparire": "apparere",
    "reprimere": "repremere",
    "rincingere": "ricingere",
    "abbruciare": "abbrusciare",
    "adoperare": "adoprare adovrare",
    "affocare": "affuocare",
    "aggradare": "aggratare",
    "aiutare": "aitare atare",
    "approvare": "approbare",
    "augurare": "agurare",
    "baciare": "basciare",
    "bruciare": "brusciare",
    "caricare": "carcare",
    "castigare": "gastigare",
    "circolare": "circulare",
    "condiscendere": "condescendere",
    "consacrare": "consecrare",
    "contraddire": "contradire",
    "contrapporre": "contraporre",
    "contrastare": "contastare",
    "coperchiare": "coverchiare",
    "coprire": "covrire",
    "creare": "criare",
    "cucire": "cuscire",
    "declinare": "dichinare",
    "desiderare": "disiderare disirare disiare",
    "dettare": "dittare",
    "dichiarare": "dichiarire",
    "discaricare": "discarcare",
    "discoprire": "discovrire",
    "disobbedire": "disobedire",
    "disserrare": "diserrare",
    "domandare": "dimandare",
    "dubitare": "dubbiare",
    "empire": "empiere",
    "entrare": "intrare",
    "esaltare": "essaltare",
    "esaminare": "essaminare",
    "esprimere": "espremere",
    "ferire": "fedire",
    "fumare": "fummare",
    "gettare": "gittare",
    "guarire": "guerire",
    "immaginare": "imaginare maginare",
    "inoltrare": "innoltrare",
    "insorgere": "insurgere",
    "intepidire": "intepidare",
    "involuppare": "inviluppare",
    "irretire": "inretire",
    "lasciare": "lassare",
    "lodare": "laudare",
    "maculare": "macolare",
    "martoriare": "marturare marturiare",
    "meravigliare": "maravigliare",
    "meritare": "mertare",
    "navigare": "navicare",
    "nominare": "nomare",
    "nuotare": "notare",
    "nutrire": "nodrire",
    "obbedire": "ubidire obedire",
    "offrire": "offerire offerere",
    "operare": "ovrare",
    "osare": "ausare",
    "partorire": "parturire",
    "pentire": "pentere",
    "perseverare": "persevrare",
    "prescrivere": "prescribere",
    "proferire": "proferere",
    "promettere": "impromettere",
    "provvedere": "provedere",
    "puntare": "pontare",
    "quietare": "quetare",
    "raccappricciare": "raccapricciare",
    "rammaricare": "rammarcare",
    "riaccendere": "raccendere",
    "ricoverare": "ricovrare",
    "riedere": "redire",
    "rinnovare": "rinovare rinovellare",
    "rinnovellare": "rinovellare",
    "risiedere": "risedere",
    "risorgere": "risurgere",
    "rovinare": "ruinare",
    "ruotare": "rotare",
    "sapere": "savere",
    "scoprire": "scovrire",
    "scuotere": "escotere",
    "sembrare": "sembiare",
    "sillogizzare": "silogizzare",
    "soddisfare": "sodisfare satisfare",
    "soffrire": "sofferire",
    "sollevare": "solevare",
    "soprapporre": "sopraporre",
    "sorgere": "surgere",
    "sospettare": "sospecciare",
    "soverchiare": "soperchiare",
    "sovraggiungere": "sovragiungere",
    "sovrastare": "soprastare",
    "sperimentare": "spermentare",
    "stemperare": "stemprare",
    "sublimare": "soblimare",
    "succhiare": "succiare",
    "suonare": "sonare",
    "svernare": "sbernare",
    "temperare": "temprare",
    "tenzonare": "tencionare",
    "trafugare": "trafuggare",
    "traslare": "traslatare",
    "trasparire": "trasparere",
    "tremare": "tremere",
    "trionfare": "triunfare",
    "vegliare": "vegghiare",
    "visitare": "vicitare",
}

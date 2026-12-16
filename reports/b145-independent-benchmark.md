# B145 — Campione separato, prova reale PWA

Otto ancore fissate prima di osservare le risposte; non sono le dieci parole del benchmark B141/B142. Un solo equivalente atteso per prova e accezione esplicita per i casi ambigui. Il protocollo misura il recupero del traducente atteso, non tutti i traducenti validi: niente precisione/F1. È un piccolo campione scelto, non aleatorio, né valutazione da un secondo annotatore.

## Browser pubblico
Aprire https://kkongiu.github.io/LatinoItaliano/, abilitare UI accessibile, selezionare **Italiano–latino**, lasciare disattivato **Includi riferimenti nel testo**, inserire una parola alla volta e premere Invio. Attendere la risposta pertinente prima di leggere le prime dieci schede traduzione/riferimento dall'alto. Rango = prima scheda con il lemma atteso normalizzato; contare schede, anche quando due hanno lo stesso lemma. La tabella conserva solo il rango. Una lettura immediata ha mostrato le righe della ricerca precedente: non è stata usata per gli esiti.

| Ricerca | Atteso | Rango PWA | Olivetti inverso | Hoepli VoLat |
|---|---|---:|---|---|
| ponte | pons | 6 | [voce](https://www.dizionario-latino.com/dizionario-italiano-latino.php?lemma=PONTE100) | attested_in_reverse_entry |
| isola | insula | 2 | [voce](https://www.dizionario-latino.com/dizionario-italiano-latino.php?lemma=ISOLA100) | forward_entry_only |
| ago (da cucito) | acus | 1 | [voce](https://www.dizionario-latino.com/dizionario-italiano-latino.php?lemma=AGO100) | attested_in_reverse_entry |
| accampamento | castra | 1 | [voce](https://www.dizionario-latino.com/dizionario-italiano-latino.php?lemma=ACCAMPAMENTO100) | forward_entry_only |
| formica | formica | 1 | [voce](https://www.dizionario-latino.com/dizionario-italiano-latino.php?lemma=FORMICA100) | forward_entry_only |
| nuotare | nato | 2 | [voce](https://www.dizionario-latino.com/dizionario-italiano-latino.php?lemma=NUOTARE100) | not_verified |
| cenere | cinis | 1 | [voce](https://www.dizionario-latino.com/dizionario-italiano-latino.php?lemma=CENERE100) | attested_in_reverse_entry |
| nipote (figlio del figlio) | nepos | 3 | [voce](https://www.dizionario-latino.com/dizionario-italiano-latino.php?lemma=NIPOTE100) | attested_in_reverse_entry |

**4/8** top 1, **7/8** top 5, **8/8** top 10, MRR@10 **0,6875**. Il caso più netto: prima di *pons* la PWA mostra cinque verbi, tutti marcati come traduzione esatta. La scheda con *pons* esiste: è un problema di priorità/selezione, non di assenza.

## Comparazione di contenuto, non di rango
Olivetti: otto voci italiano–latino, tutte attestano l'equivalente atteso. Sono pagine di voce, non trace dei ranking di ricerca Olivetti. Hoepli VoLat attribuito esplicitamente su Corriere: [ponte](https://dizionari.corriere.it/dizionario_latino/Italiano/P/ponte.shtml), [ago](https://dizionari.corriere.it/dizionario_latino/Italiano/A/ago.shtml), [cenere](https://dizionari.corriere.it/dizionario_latino/Italiano/C/cenere.shtml) e [nipote](https://dizionari.corriere.it/dizionario_latino/Italiano/N/nipote.shtml) verificati nelle schede inverse indicizzate. [Insula](https://dizionari.corriere.it/dizionario_latino/Latino/I/insula.shtml), [castra](https://dizionari.corriere.it/dizionario_latino/Latino/C/castra_1.shtml) e [formica](https://dizionari.corriere.it/dizionario_latino/Latino/F/formica.shtml) sono riscontri in direzione opposta, esclusi dal denominatore inverso. Nuotare non verificato nella direzione richiesta. Il canale diretto Corriere non ha consentito la consultazione automatizzata; il web index ha fornito i contenuti disponibili. Non stimare rango, recall o copertura per le voci non accessibili; nessuna prova della app nativa Hoepli.

## Analisi didattica minima
Studente simulato con regola meccanica «prendi la prima scheda» vs «cerca entro cinque»: rispettivamente 4 e 7 obiettivi raggiunti su otto consultazioni isolate; non una simulazione end-to-end di traduzione di brani. Non si presume che accetti o rifiuti tutti gli altri equivalenti. Una prova di classe richiede brani e riferimenti fissati prima, inventario delle consultazioni e criterio indipendente di valutazione.

## Controlli aperti
Qui è stata provata la PWA pubblica reale; l'identità byte per byte col DB B130 congelato non è stata verificata durante questa prova. Nessun risultato attribuito a B143/B144 staging (direzione inversa non rieseguita lì), nessuna release, merge, modifiche all'app, copiatura di definizioni o B146. Caso prioritario per verifica successiva: separare compatibilità grammaticale e segnale di glossa contaminata, senza tarare sul presente campione, e usare un nuovo holdout.

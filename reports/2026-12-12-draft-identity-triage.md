# L06 — Triage delle identità canoniche e dei rinvii

12 dicembre 2026. Dopo il completamento dei lotti A–I, verifica in sola lettura sullo snapshot cumulativo costruito da 09e75da. Lo strumento cerca soltanto marcatori espliciti del testo editoriale originale: non interroga dizionari terzi, non riporta i loro contenuti e non conta come errori o voci validate le voci segnalate.

- 1.000 chiavi normalizzate, 1.025 identità; 44 identità da esaminare secondo le euristiche.
- Tre rinvii già espliciti con un solo candidato nel database: *a → ab*, *e → ex*, *fines → finis*. Nessun orfano o ciclo fra questi tre: non significa che tutti i rinvii impliciti siano risolti. La forma al plurale può avere accezioni proprie, quindi il rinvio non autorizza una fusione.
- Tre forme marcate senza un destinatario esplicito: *plures*, *plus*, *certior*. *Plus* compare anche tra le 38 identità con più etichette grammaticali. Due etichette possono essere legittime.
- Un paradigma con inizio diverso dalla chiave: *se* è indicizzato come pronome, mentre il paradigma inizia con *sui*. È una scelta editoriale da esplicitare, non una correzione automatica.
- Il controllo non cattura un'etichetta implicita in un'accezione. Nell'esempio *licet*, la scheda ha solo «verbo impersonale» come etichetta, ma contiene anche un uso congiunzionale in una seconda accezione. È un caso da rivedere sul singolo senso; il triage strutturale non può decidere se dividere l'identità.

Priorità: rivedere i tre rinvii e le tre forme comparate su evidenze puntuali, poi tipizzare le categorie a livello di accezione (partendo dai casi come *licet*) senza spezzare automaticamente le voci. I conteggi non sono una stima delle voci canoniche: dipendono da marcatori testuali e la copertura è parziale. Nessuna modifica alle definizioni, ai paradigmi o ai dati dell'app. L06 e gate di distribuzione restano aperti; entrambe le cose sono distinte dall'integrità SQLite.

Riproduzione senza fonti esterne:
```sh
python3 -m unittest discover -s pipeline -p test_audit_draft_identities.py -v
python3 pipeline/build_expansion_manifest.py --db build/identity-audit.sqlite
python3 pipeline/audit_draft_identities.py --db build/identity-audit.sqlite
python3 pipeline/release_audit.py --db build/identity-audit.sqlite --expect-blocked
```
Tre test per omonimie, rinvii mancanti/circolari, normalizzazione e sola lettura. Il JSON emesso contiene solo ID, etichette e chiavi delle bozze originali. Non duplica coda semantica, benchmark o acquisizione esterna.

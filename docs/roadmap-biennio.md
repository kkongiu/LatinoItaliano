# LatinoItaliano Biennio 1.0 — 12 dicembre 2026
Priorità approvata: seconda superiore, inizialmente liceo scientifico ordinario; mantenere estensione futura a classico e altri anni. Non attendere 50.000 lemmi per la beta biennio. C32 resta baseline verificata: 1000 chiavi originali, 1025 identità, 2038 sensi in bozza, 4830 analisi, 397 identità con forme; staging esterno 5000 chiavi candidate, nessun diritto o senso indipendentemente approvato. Obiettivi, non risultati.

| Fase | Lavoro e criterio |
|---|---|
| B01 | Baseline su campione classico fisso, separata da benchmark reale di versioni scolastiche; misurare originale offline e staging C20 5000 sullo stesso campione, niente refusi come successi. |
| B02 | Acquisire con docenti almeno 60 brani brevi legittimamente utilizzabili, 30 sviluppo/30 test congelato per opera o provenienza, distribuire tra periodi dell'anno e scuole; registrare licenze, livello, costrutti e identificativi anonimi. |
| B03 (C33–35) | Priorità grammaticale da programmi e lacune: terza declinazione, congiuntivi e perfetti, passive, deponenti, pronomi, participi, ablativo assoluto, infinitive, finali, consecutive e cum narrativo. Test per identità e feature; non basta riconoscere una stringa. |
| B04 | Selezionare lemmi dal solo sviluppo; ordinare per frequenza, diffusione tra brani e valore didattico; verificare accezioni e paradigmi. Target 5000 chiavi consultabili e controllate, non placeholder. |
| B05 (C36–37) | Verifica linguistica indipendente e diritti per snapshot; valutare lemma corretto e senso accettabile, ambiguità e astensioni; integrare direttamente materiale libero, mantenere separate solo componenti incompatibili. |
| B06 | Target >=95% token lookup esatto/forma sul test scolastico congelato, >=90% per brano come obiettivo, riportare macro e micro; separare nomi propri, enclitiche e forme sconosciute. Misurare correttezza morfologica e semantica su campione annotato, non dedurla dalla copertura. |
| B07 (C38) | PWA unica offline su GitHub Pages, iPad/Android/desktop; test fisici in modalità aereo, accessibilità, p95 <=200ms; niente rilascio dati non approvati. |
| B08 | Prove volontarie con docenti/studenti, consenso, nessun dato identificativo; errori, tempi, affaticamento e confronto con vocabolario abituale. |
| B09 | Beta biennio e rilascio solo dopo gate legale, editoriale, tecnico e didattico. |

I programmi di seconda non sono uniformi. Riferimenti curricolari: programma di seconda scientifico su Atuttascuola (Eutropio e Nepote); Liceo Gullace 2023/24 e progettazione IIS Ramadù 2025 (declinazioni, congiuntivo, passivo, participi e sintassi). Non copiare testi moderni dei manuali. Proxy B01 usa edizioni classiche con blob fissati; niente testo sorgente redistribuito. Non dichiarare 95% raggiunto sulla base di proxy o training. Manteniamo obiettivo vocabolario generale L07 indicativo 50k, rete neurale rinviata a v1.1.

Aggiornamento editoriale 12 dicembre 2026: dare priorità alla ricostruzione e rielaborazione di fonti storiche effettivamente libere, con documentazione per acquisizione e verifiche filologiche; non attendere una provenienza parola per parola per i dati linguistici non protetti. Linux x86-64 è piattaforma di test aggiuntiva. Nessun cambiamento ai criteri B06 o B09.

Decisione 12 dicembre 2026: PWA come canale unico principale; Flutter nativo resta storico/compatibilità, niente nuova infrastruttura Running Fast. Pubblicazione dimostrativa autorizzata dal titolare, non sostituisce B09. Test automatici Chromium/WebKit e successivi test fisici iPad/Android in modalità aereo.

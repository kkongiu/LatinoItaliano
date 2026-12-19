# B158 — candidato locale unificato e anteprima privata (19 dicembre 2026)

Il vocabolario pubblico resta B130: non è stato pubblicato un nuovo pacchetto. Il candidato combina 7 voci bibliche B156 e 22 voci giuridiche medievali B157: da 60.510 a 60.539 voci. Su tutte le tabelle esistenti, solo aggiunte (29 entry e 31 accoppiate sense/sense_text), eccetto una modifica intenzionale al metadato di provenienza locale. quick_check e foreign_key_check positivi; SHA del candidato registrato nel sommario. Nessun testo sorgente continuo nel provino.

## Provenienza e gate di distribuzione

L'esatto TEI importato in B130 (SHA 421782f2…) ha un avviso restrittivo specifico. L'XML fornito dal titolare del progetto (SHA 3a584725…) include dichiarazione esplicita CC BY-SA 4.0 e richieste di credito, link, conservazione del traceback ove possibile e offerta delle modifiche. I corpi a partire da <text> sono stati nuovamente confrontati byte per byte e coincidono. In B158 si è ricondotto solo il metadato locale di provenienza al file con intestazione esplicita, senza cambiare ID, testo, locatori o relazioni: 51.596 entry_source, 101.992 sense_source e 223.648 sense_text. Questa è una prova documentale sulla filiera di quelle righe, non revisione della traduzione o permesso di ripubblicare tutto il pacchetto. Lo stato di redistribuzione resta pending.

Il manifesto inventaria separatamente le 223.648 traduzioni collegate a Perseus, le 6.029 glosse editoriali draft senza source_document (5.998 preesistenti), le 106.265 forme senza source_document e le altre tabelle. Assenza di link non dimostra illecito né costituisce una licenza: occorre ricondurre le forme al lotto realmente usato o escluderle dal candidato, verificare gli editoriali e separare i dati adatti alla distribuzione dalle proposte di staging. Il bundle servito ha avvisi non allineati: manca almeno il testo completo BY-SA nel manifest degli asset; avvisi, export BY-SA indipendente, provenienza e dipendenze devono descrivere esattamente il pacchetto effettivamente pubblicato. Non è stato contattato nessuno, né dichiarato chiuso L06.

## Provino

Consegnato privatamente come file HTML autonomo con le sole 29 aggiunte, ricerca in latino e italiano, filtro biblico/medievale e rimandi ai luoghi attestati. Testato da file senza connessione in Chromium a larghezza desktop e 375px: 29 risultati iniziali, filtri 7/22, ricerca normalizzata, zero per query inesistente, nessuno scroll orizzontale. Questo test non sostituisce una installazione PWA su iPad.

## Seguito

Separare il pacchetto di soli dati distribuibili e riprodurre le forme da snapshot autorizzato o tenerle fuori dal nuovo export. Chiudere attribuzione offline e test sul pacchetto esatto; se possibile senza alterare B130, valutare un'anteprima pubblica online distinta, chiaramente non offline. Non usare il file da lavoro come rilascio, non assimilare la prova WebKit Linux a Safari reale.

Il controllo del pacchetto ha trovato anche 765.540 righe in morphology_form, distinte da form e prive di un riferimento diretto a source_document in quella tabella. Non vanno sommate ai lemmi né rese distribuibili per implicazione. Build metadata preesistente: DEMONSTRATION_ONLY, editorial_status=draft, source_verification=none. Sul candidato non sono state modificate queste dichiarazioni.

Controllo supplementare: 0/106.265 righe di form hanno la medesima coppia (entry_id, search_key) nel join app_morphology_entry → morphology_form; anche il confronto che aggiunge il codice UniMorph dà zero. Le due corsie del pacchetto non si possono attribuire insieme sulla base dei dati interni attuali. Non se ne deduce la provenienza di nessuna delle due.

## Verifica PWA locale

Specchio della PWA Pages effettivamente servita, bundle Chromium 145.0.7632.6. Sul candidato unificato: 29/29 dirette e 29/29 inverse online, 29/29 dirette e 29/29 inverse dopo chiusura del browser, stop del server e riapertura dello stesso profilo; verifica di intestazione e prima glossa per ogni voce. Profilo vergine offline negativo. Questa prova non aggiorna B130 e non dimostra l'offline Safari/iPad.

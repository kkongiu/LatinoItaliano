# B132 — acquisizione confermata e riferimento alle scansioni
14 dicembre 2026. Verifica indipendente, senza importare voci né modificare la B130.

Il [run B132](https://github.com/kkongiu/LatinoItaliano/actions/runs/49265002705) ha prodotto l'artefatto 16740362113 allo SHA sorgente 4c0edd79cc7398b05faa4a0f7d7ccc89ac24cc08. Verificati ZIP (60.959.900 B; SHA-256 nel risultato), dimensioni e SHA-256 di tutti e nove i file TXT/DjVu XML/scandata registrati. I tre volumi contengono davvero testo OCR: non è soltanto il buon esito della pipeline.

| Copia | Oggetti DjVu | Con parole OCR | Fogli in scandata | Dimensioni corrispondenti senza offset |
|---|---:|---:|---:|---:|
| [Georges–Calonghi, latino–italiano 1898](https://archive.org/details/dizionariolatino00calouoft) | 1.466 | 1.458 | 1.496 | 1.466/1.466 |
| [Calonghi–Rivoire, italiano–latino 1895](https://archive.org/details/dizionarioitalia00calo) | 776 | 769 | 780 | 776/776 |
| [Georges–Calonghi, latino–italiano 1896](https://archive.org/details/dizionariolatino02geor) | 1.464 | 1.455 | 1.470 | 1.464/1.464 |

Per localizzare un riscontro usare il suffisso numerico `usemap` del DjVu XML come chiave `leafNum` in scandata, non la posizione dell'oggetto nel file né il numero a stampa. Nel volume 1898 la numerazione DjVu ha salti e le dimensioni sono quasi costanti: le dimensioni da sole non distinguono bene un offset errato, mentre l'offset zero non punta mai a fogli esclusi. Le coordinate OCR ci sono e i riquadri passano i controlli geometrici; ciò non misura accuratezza delle parole, confini delle voci, ordine delle colonne o completezza della scansione. Non trattare le zone OCR come colonne tipografiche. Per riprodurre dai file originali: `python3 b132_layout_check.py <artefatto.zip>`.

**Diritti e uso.** I metadati dei tre oggetti non dichiarano `rights` né `licenseurl`; solo la copia 1898 registra anche il flag `NOT_IN_COPYRIGHT`, che non è da solo una licenza del derivato. Per l'inverso la scheda coattribuisce Pietro Rivoire: non concludere pubblico dominio per entrambi i volumi usando soltanto le date di Georges e Calonghi. La [prefazione del traduttore](https://it.wikisource.org/wiki/Dizionario_Latino-Italiano_(Georges,_Calonghi)/Prefazione_del_traduttore) distingue anche il suo contributo nel volume latino–italiano. Tenere separati opera, scansione, OCR e trascrizione comunitaria. Nessuna autorizzazione di redistribuzione presunta; qui si archiviano solo metadati operativi, conteggi e codice, non scansioni o OCR.

**Prossimo test.** Usare i riferimenti per annotare alla cieca un piccolo campione stratificato direttamente sulle immagini (inizi/fini, salti di colonna e di pagina), quindi misurare gli errori OCR e l'accordo con B130. Non usare l'OCR grezzo come verità o aggiungerlo all'app; nessun gate L06 superato.

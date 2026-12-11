# Registro delle fonti — verifica 11 dicembre 2026

Queste verifiche documentali permettono lo sviluppo di importatori; non sono parere legale. Nessun dump grezzo è incluso nel prototipo Flutter. Per ogni release conservare URL, autore/curatore, versione e checksum, attribuzione consultabile offline, licenza integrale e modifiche. I dati derivati sotto CC BY-SA devono essere resi disponibili rispettando la licenza, senza vincoli aggiuntivi incompatibili; la scelta di licenza del codice originale resta separata.

| Fonte | Evidenza | Decisione |
|---|---|---|
| Lewis & Short, PerseusDL/lexica | https://github.com/PerseusDL/lexica dichiara CC BY-SA 4.0; https://github.com/CIRCSE/LewisShort conferma licenza della fonte digitale. XML eng1 SHA-256 421782f2b444f2705077745e7b0455314bb0ebaee3d66acf0110f88e4b5a121c | Riferimento semantico; verificare dichiarazioni nel TEI e conservare attribuzioni prima di un export. |
| Kaikki italiano | https://kaikki.org/itwiktionary/ ; https://it.wiktionary.org/wiki/Aiuto:Copyright dichiara CC BY-SA 4.0 e, salvo eccezioni, GFDL 1.3+. SHA-256 b6c6ea08ed3fc6defa8d8b69cf5d65da6b09e4c24e347692aeea2a6351ead8cb | Candidati di flessioni e definizioni; conservare link alla voce, cronologia autori/attribuzione e provenienza. Escludere materiali con condizioni diverse e dati non testuali. |
| Calonghi 1896 | https://commons.wikimedia.org/wiki/File:Dizionario_della_lingua_latina_-_Latino-Italiano_-_Georges,_Calonghi_1896.djvu attribuisce scansione dello stesso item Archive a pubblico dominio. | Originale storico di pubblico dominio; controllare condizioni della specifica digitalizzazione OCR. Le trascrizioni Wikisource hanno condizioni proprie, non confonderle con scansione. |
| Forcellini | release HTML v1.3 non contiene un archivio lessicale completo | Escluso per ora; cercare alternativa documentata. |
| Castiglioni–Mariotti | riferimento qualitativo | Nessuna estrazione o riproduzione del database proprietario. |

Il rilascio del vocabolario finale resta subordinato a revisione filologica e verifica delle attribuzioni dei singoli contenuti. In particolare, non è ancora stabilito quale parte delle definizioni italiane sarà originale o derivata.

## Estensione del 12 dicembre — fonti italiane storiche

Il [rapporto con scansioni, locator e prove OCR](../reports/2026-12-12-calonghi-vallauri-audit.md) distingue accesso, versione e diritti:

- **Georges–Calonghi 1898 (Toronto):** PDF della scansione contrassegnato pubblico dominio su Commons; OCR DjVu scaricato e campionato, non preso come ripubblicabile per estensione automatica. Fonte di confronto complementare al 1896, non sommare i due corpora.
- **Calonghi–Rivoire 1895:** direzione italiano→latino verificata sull'immagine di *ragione*. OCR disponibile; la specifica digitalizzazione/derivato non è approvata per redistribuzione da questo audit.
- **Vallauri 1877 (Mori):** scheda attiva, due link ai PDF in 404. Alternative Google di altra edizione individuate, file e condizioni non verificati; nessuna importazione. **Bazzarini–Vallauri:** catalogato, copia digitale completa non verificata.
- **Olivetti:** [condizioni](https://www.dizionario-latino.com/dizionario-latino-termini.php) non consentono estrazione o riuso in massa senza permesso. **Castiglioni–Mariotti, Campanini–Carboni moderno e Vallauri/Systems** sono riferimenti, non fonti da estrarre. Nessuna licenza di esportazione presunta per Lemma o per altri portali.

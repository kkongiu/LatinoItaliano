# B148: esperimento sul ranking italiano → latino (17 dicembre 2026)
Baseline B147, commit e24237cd4f5f06f322189fcef8695ea69afa7383. Reconstruire lo
staging con la pipeline B147, confrontando due chiamate all'identico repository.
Variante esplicitamente off per default: nell'ordine esistente di pertinenza,
solo per query di una parola con suffisso d'infinito italiano (anche riflessivo),
promuovere i verbi classificati con glossa lessicale esatta rispetto agli altri
candidati dello stesso livello. Nessun filtro, nuova query SQL o cambio ai dati.
Non assumere che un suffisso stabilisca il POS: includere sostantivi omografi o
con finali simili. Non cambiare né ricerca latino→italiano né savedOnly.

Campione congelato in app/test/b148_holdout.json prima delle nuove uscite:
sonde didattiche manuali con uno o più equivalenti plausibili, non gold
editoriale esaustivo. Sono indipendenti dal campione usato per la prima
diagnosi nella direzione inversa, non una traduzione scolastica cieca. Report
separato per verbi e controlli nominali, anche per copertura assente (non
chiamare un nuovo candidato un miglioramento d'ordine). Verificare su tutte le
sonde nuove e 298 congelate identità esatta degli ID/tier e delle schede,
classifiche avanti immutate. Per promuovere a ulteriore revisione (mai a
pubblicazione): almeno 2 primi posti in più nel nuovo gruppo verbi, zero
regressioni di copertura top-5 sui riferimenti nominali e verbali. Wall time
diagnostico, non un test iPad. Nessun deploy, merge o nuovi dati distribuiti.

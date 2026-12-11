# Pipeline dati

Python 3, solo libreria standard. L01–L03: primo audit Kaikki, senza redistribuire il dump.

```sh
python3 pipeline/audit_kaikki.py --self-test
python3 pipeline/audit_kaikki.py --download --input raw/kaikki-la.jsonl --output reports/local/kaikki.json
```

Il download non sovrascrive snapshot esistenti. Conservare file, hash, data, licenza e versione; il link Kaikki è mobile, non una release immutabile. Per ripetere su un file già acquisito omettere --download; supportato anche JSONL gzip. Le metriche di gloss_candidate non equivalgono a lemmi o definizioni italiane validate. La classificazione usa metadati espliciti e va affinata su dati reali. Nessun dato di terzi va committato senza audit.

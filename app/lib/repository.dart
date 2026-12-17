import 'dart:convert';
import 'storage_native.dart' if (dart.library.js_interop) 'storage_web.dart' as storage;
import 'package:path/path.dart' as p;
import 'package:sqflite/sqflite.dart';
import 'search.dart';

class DictionaryRepository {
  final Database db;
  final Database prefs;
  DictionaryRepository(this.db,this.prefs);
  // B146: only use the filtered view when installed; older assets remain supported.
  // The chosen identifier is internal and never built from user input.
  Future<bool>? _hasQuarantineView;
  Future<bool> get hasQuarantineView => _hasQuarantineView ??= db.rawQuery(
    "SELECT name FROM sqlite_master WHERE type='view' AND name='b143_visible_sense_text'"
  ).then((rows)=>rows.isNotEmpty);
  Future<List<Map<String,Object?>>> _visibleQuery(String sql,[List<Object?>? args]) async {
    final table = RegExp(r'\bsense_text\b');
    if(table.hasMatch(sql) && await hasQuarantineView) {
      sql=sql.replaceAll(table,'b143_visible_sense_text');
    }
    return db.rawQuery(sql,args);
  }
  Future<bool>? _expanded;
  Future<bool> get expanded => _expanded ??= _visibleQuery("SELECT name FROM sqlite_master WHERE type='view' AND name='app_morphology_lookup'").then((rows)=>rows.isNotEmpty);
  Future<Map<String,int>>? _statistics;
  Future<Map<String,String>> dictionaryInfo() async => {for(final r in await db.query('build_metadata')) r['key'] as String:r['value'].toString()};
  static const appRelease='V4 experimental · B146';
  static const dataRelease='B088 · 2026-12-13';
  String morphLabel(Map<String,Object?> row) {
    const labels={'VerbForm':'Forma','Mood':'Modo','Tense':'Tempo','Aspect':'Aspetto','Voice':'Voce','Person':'Persona','Number':'Numero','Case':'Caso','Gender':'Genere','Degree':'Grado','Fin':'finita','Inf':'infinito','Part':'participio','Ger':'gerundio','Gdv':'gerundivo','Sup':'supino','Ind':'indicativo','Sub':'congiuntivo','Imp':'imperativo','Pres':'presente','Past':'passato','Fut':'futuro','Pqp':'piuccheperfetto','Perf':'perfetto','Act':'attiva','Pass':'passiva','Sing':'singolare','Plur':'plurale','Nom':'nominativo','Gen':'genitivo','Dat':'dativo','Acc':'accusativo','Abl':'ablativo','Voc':'vocativo','Loc':'locativo','Masc':'maschile','Fem':'femminile','Neut':'neutro'};
    final ud=row['ud'] as String? ?? '';
    return 'LatInfLexi · '+(ud.isEmpty?(row['analysis_code'] as String):ud.split('|').map((x){final p=x.split('=');return p.length==2?'${labels[p[0]]??p[0]}: ${p[0]=='Aspect'&&p[1]=='Imp'?'imperfettivo':labels[p[1]]??p[1]}':x;}).join(', '));
  }
  static Future<DictionaryRepository> open() async {
    final root=await getDatabasesPath();
    final path=await storage.prepareDictionary(root,'latinoitaliano-b083.sqlite');
    final db=await openDatabase(path,readOnly:true);
    final meta=await db.query('build_metadata',where:'key=?',whereArgs:['release_status']);
    if(meta.isEmpty || meta.first['value']!='DEMONSTRATION_ONLY') {
      await db.close();throw StateError('Database dimostrativo non riconosciuto');
    }
    final prefs=await openDatabase(p.join(root,'learning-prefs-v1.sqlite'),version:2,onCreate:(d,v) async {
      await d.execute('CREATE TABLE pref(k TEXT PRIMARY KEY, v TEXT NOT NULL)');
      await d.execute('CREATE TABLE bookmark(entry_id INTEGER PRIMARY KEY)');
      await createReviewTable(d);
    },onUpgrade:(d,oldVersion,newVersion) async {
      if(oldVersion<2)await createReviewTable(d);
    });
    await storage.restorePreferences(prefs);
    return DictionaryRepository(db,prefs);
  }
  static Future<void> createReviewTable(Database d) => d.execute('CREATE TABLE IF NOT EXISTS review_state(entry_id INTEGER PRIMARY KEY, due_ms INTEGER NOT NULL, interval_days INTEGER NOT NULL)');
  Future<String> exportProgress() async {
    return prefs.transaction((txn) async => jsonEncode({
      'format':'latinoitaliano-progress-v1','dictionary':dataRelease,
      for(final table in ['pref','bookmark','review_state']) table:await txn.query(table)
    }));
  }
  Future<void> importProgress(String raw) async {
    if(raw.length>20000000)throw const FormatException('Backup troppo grande');
    final decoded=jsonDecode(raw);
    if(decoded is! Map || decoded['format']!='latinoitaliano-progress-v1' || decoded['dictionary']!=dataRelease)throw const FormatException('Backup o versione non compatibile');
    final rows=<String,List<Map<String,Object?>>>{};
    for(final table in ['pref','bookmark','review_state']){
      final list=decoded[table];
      if(list is! List)throw const FormatException('Tabella mancante');
      rows[table]=[];
      for(final item in list){
        if(item is! Map)throw const FormatException('Riga non valida');
        final r=Map<String,Object?>.from(item);
        if(table=='pref'){
          if(r.length!=2||r['k'] is! String||r['v'] is! String)throw const FormatException('Preferenza non valida');
        }else{
          if(r['entry_id'] is! int || (r['entry_id'] as int)<=0 || (await db.query('entry',columns:['id'],where:'id=?',whereArgs:[r['entry_id']])).isEmpty)throw const FormatException('Voce non disponibile');
          if(table=='bookmark' && r.length!=1)throw const FormatException('Preferito non valido');
          if(table=='review_state'&&(r.length!=3||r['due_ms'] is! int||r['interval_days'] is! int||(r['due_ms'] as int)<0||(r['interval_days'] as int)<0||(r['interval_days'] as int)>60))throw const FormatException('Ripasso non valido');
        }
        rows[table]!.add(r);
      }
    }
    final ids=rows['bookmark']!.map((r)=>r['entry_id']).toSet();
    if(rows['review_state']!.any((r)=>!ids.contains(r['entry_id'])))throw const FormatException('Ripasso senza preferito');
    await prefs.transaction((txn) async {
      for(final table in ['pref','bookmark','review_state']){
        for(final row in rows[table]!)await txn.insert(table,row,conflictAlgorithm:ConflictAlgorithm.replace);
      }
    });
    await storage.persistPreferences(prefs);
  }
  Future<Map<String,String>> settings() async =>
    {for(final r in await prefs.query('pref')) r['k'] as String:r['v'] as String};
  Future<void> save(String k,String v) async {
    await prefs.insert('pref',{'k':k,'v':v},conflictAlgorithm:ConflictAlgorithm.replace);
    await storage.persistPreferences(prefs);
  }
  Future<bool> isSaved(int id) async => (await prefs.query('bookmark',where:'entry_id=?',whereArgs:[id])).isNotEmpty;
  Future<void> toggleSaved(int id) async {
    if(await isSaved(id)) {
      await prefs.transaction((txn) async {
        await txn.delete('bookmark',where:'entry_id=?',whereArgs:[id]);
        await txn.delete('review_state',where:'entry_id=?',whereArgs:[id]);
      });
    }
    else {await prefs.insert('bookmark',{'entry_id':id});}
    await storage.persistPreferences(prefs);
  }
  SearchHit hit(Map<String,Object?> r,int tier,{int distance=0,List<String> analyses=const [],bool segmented=false}) =>
    SearchHit(id:r['id'] as int,lemma:r['lemma'] as String,pos:r['pos'] as String,
      paradigm:r['paradigm'] as String? ?? '',tier:tier,distance:distance,analyses:analyses,segmented:segmented);
  Future<List<SearchHit>> search(String input,{bool reverse=false,bool savedOnly=false,bool reverseBroad=false,bool experimentalReverseRank=false}) async {
    final k=latinKey(input);
    if(savedOnly) {
      final ids=(await prefs.query('bookmark')).map((r)=>r['entry_id'] as int).toList();
      if(ids.isEmpty)return [];
      final rows=await db.query('entry',where:'id IN ('+ids.map((_)=>'?').join(',')+')',whereArgs:ids);
      return rankHits(rows.map((r)=>hit(r,0)));
    }
    if(k.isEmpty || k.length>64)return [];
    if(reverse) {
      final q=input.trim().toLowerCase();
      final rows=await _visibleQuery('''SELECT e.*,t.text AS matched_text FROM entry e JOIN sense s ON s.entry_id=e.id
        JOIN sense_text t ON t.sense_id=s.id WHERE t.lang='it' AND instr(lower(t.text),?)>0''',[q]);
      final best=<int,SearchHit>{};
      for(final r in rows){
        final tier=italianMatchTier(q,r['matched_text'] as String);
        if(tier==null || (!reverseBroad && tier>1))continue;
        final h=hit(r,tier,analyses:[r['matched_text'] as String]);
        if(!best.containsKey(h.id)||h.tier<best[h.id]!.tier)best[h.id]=h;
      }
      return experimentalReverseRank ? rankItalianExperiment(q,best.values) : rankHits(best.values);
    }
    final direct=await db.query('entry',where:'search_key=?',whereArgs:[k]);
    final form=await _visibleQuery('''SELECT e.*, f.analysis_it FROM form f JOIN entry e ON e.id=f.entry_id
      WHERE f.search_key=? ORDER BY f.id''',[k]);
    final hasMorph=await expanded;
    final extra=hasMorph?await _visibleQuery('''SELECT e.*, f.ud,f.analysis_code FROM app_morphology_lookup f JOIN entry e ON e.id=f.entry_id WHERE f.search_key=?''',[k]):<Map<String,Object?>>[];
    final ids=<int,Map<String,Object?>>{};
    final analyses=<int,List<String>>{};
    for(final r in [...direct,...form,...extra]){ids[r['id'] as int]=r;}
    for(final r in form){
      final l=analyses.putIfAbsent(r['id'] as int,()=>[]);
      final x=r['analysis_it'] as String;if(!l.contains(x))l.add(x);
    }
    for(final r in extra){final l=analyses.putIfAbsent(r['id'] as int,()=>[]);final x=morphLabel(r);if(!l.contains(x))l.add(x);}
    // Transfer analysis only as an explicitly labelled spelling candidate.
    // Keep source identities, all homonyms and original analyses independently accessible.
    if(hasMorph&&extra.isNotEmpty){
      final paradigmIds=extra.map((r)=>r['id'] as int).toSet().toList();
      final links=await _visibleQuery('''SELECT e.*,l.paradigm_id FROM app_morphology_link l
        JOIN entry e ON e.id=l.entry_id WHERE l.paradigm_id IN ('''+paradigmIds.map((_)=>'?').join(',')+''')
        AND EXISTS(SELECT 1 FROM sense s JOIN sense_text t ON t.sense_id=s.id
          WHERE s.entry_id=e.id AND t.lang='it' AND length(trim(t.text))>0)''',paradigmIds);
      for(final row in links){
        final id=row['id'] as int;
        final source=row['paradigm_id'] as int;
        ids[id]=row;
        final a=analyses.putIfAbsent(id,()=>[]);
        for(final v in analyses[source]??<String>[]){
          final label='Candidato per grafia · '+v;
          if(!a.contains(label))a.add(label);
        }
      }
    }
    final exactIds=direct.map((r)=>r['id'] as int).toSet();
    final translated=<int>{};
    final reviewed=<int>{};
    final keys=ids.keys.toList();
    for(var i=0;i<keys.length;i+=400){
      final batch=keys.skip(i).take(400).toList();
      final rows=await _visibleQuery("""SELECT s.entry_id, MAX(CASE WHEN t.review_status='reviewed' THEN 1 ELSE 0 END) AS reviewed
        FROM sense s JOIN sense_text t ON t.sense_id=s.id WHERE t.lang='it' AND length(trim(t.text))>0
        AND s.entry_id IN ("""+batch.map((_)=>'?').join(',')+""") GROUP BY s.entry_id""",batch);
      for(final r in rows){translated.add(r['entry_id'] as int);if(r['reviewed']==1)reviewed.add(r['entry_id'] as int);}
    }
    final result=ids.entries.map((x)=>hit(x.value,exactIds.contains(x.key)?0:1,
      distance:reviewed.contains(x.key)?0:translated.contains(x.key)?1:2, analyses:analyses[x.key]??[])).toList();
    if(result.isEmpty){
      for(final part in encliticCandidates(k).entries){
        final rows=await _visibleQuery('''SELECT e.*, f.analysis_it FROM form f JOIN entry e ON e.id=f.entry_id
          WHERE f.search_key=? UNION ALL SELECT e.*, NULL AS analysis_it FROM entry e WHERE e.search_key=?''',[part.key,part.key]);
        for(final row in rows){
          final id=row['id'] as int;
          ids[id]=row;
          final a=analyses.putIfAbsent(id,()=>[]);
          final label='Possibile scomposizione: '+part.key+' + '+part.value;
          if(!a.contains(label))a.add(label);
          final desc=row['analysis_it'] as String?;
          if(desc!=null&&!a.contains(desc))a.add(desc);
        }
      }
      result.addAll(ids.entries.map((x)=>hit(x.value,1,analyses:analyses[x.key]??[],segmented:true)));
    }
    final prefix=await db.query('entry',where:'search_key>=? AND search_key<? AND search_key<>?',
      whereArgs:[k,k+'\uFFFF',k],limit:100);
    for(final r in prefix){if(!ids.containsKey(r['id'])){ids[r['id'] as int]=r;result.add(hit(r,2));}}
    if(k.length>=3 && result.isEmpty) {
      for(final r in await db.query('entry',columns:['id','lemma','pos','paradigm','search_key'],where:'length(search_key) BETWEEN ? AND ?',whereArgs:[k.length-1,k.length+1])){
        if(ids.containsKey(r['id']))continue;
        final candidate=r['search_key'] as String;
        if((candidate.length-k.length).abs()>1)continue;
        final d=editDistance(k,candidate);
        if(d<=1)result.add(hit(r,3,distance:d));
      }
    }
    return rankHits(result);
  }
  Future<List<Map<String,Object?>>> senses(int id) => _visibleQuery('''SELECT s.id,s.sort_order,t.text,
      x.latin_text,x.italian_text FROM sense s JOIN sense_text t ON t.sense_id=s.id
      LEFT JOIN example_draft x ON x.sense_id=s.id
      WHERE s.entry_id=? AND t.lang='it' ORDER BY s.sort_order''',[id]);
  Future<List<Map<String,Object?>>> suggestions(int id,String profile) => _visibleQuery('''
      SELECT s.id,s.sort_order,t.text,g.label_it,g.explanation_it,p.priority
      FROM sense s JOIN sense_text t ON t.sense_id=s.id
      JOIN sense_topic st ON st.sense_id=s.id JOIN grammar_topic g ON g.id=st.topic_id
      JOIN profile_topic p ON p.topic_id=g.id
      WHERE s.entry_id=? AND p.profile_id=? AND t.lang='it'
      ORDER BY p.priority DESC,s.sort_order''',[id,profile]);

  Future<List<Map<String,Object?>>> annotations(int id) => _visibleQuery('''SELECT s.sort_order,n.note,n.decision
      FROM demo_editorial_note n JOIN sense s ON s.id=n.sense_id WHERE s.entry_id=? ORDER BY s.sort_order''',[id]);
  Future<List<Map<String,Object?>>> classicalExamples(int id) => _visibleQuery('''SELECT s.sort_order,x.author,x.work,x.locus,x.latin,x.italian,x.status
      FROM classical_example x JOIN sense s ON s.id=x.sense_id WHERE s.entry_id=? ORDER BY s.sort_order,x.author,x.locus''',[id]);
  Future<List<Map<String,Object?>>> locutions(int id) => _visibleQuery('''SELECT s.sort_order,l.latin,l.italian,l.note
      FROM demo_locution l JOIN sense s ON s.id=l.sense_id WHERE s.entry_id=? ORDER BY s.sort_order,l.latin''',[id]);
  Future<List<Map<String,Object?>>> contextSuggestions(int id,String context) async {
    final words=RegExp(r'[A-Za-zÀ-ž]+').allMatches(context).map((m)=>latinKey(m.group(0)!)).toSet();
    if(words.isEmpty)return [];
    final rows=await _visibleQuery('''SELECT s.id,s.sort_order,t.text,c.cue FROM demo_context_cue c
      JOIN sense s ON s.id=c.sense_id JOIN sense_text t ON t.sense_id=s.id
      WHERE s.entry_id=? AND t.lang='it' ORDER BY s.sort_order''',[id]);
    final scores=<int,int>{};final hits=<int,Map<String,Object?>>{};
    for(final r in rows){if(words.contains(r['cue'])){
      final sid=r['id'] as int;scores[sid]=(scores[sid]??0)+1;hits[sid]=r;
    }}
    final out=hits.values.toList();out.sort((a,b){
      final d=scores[b['id']]!.compareTo(scores[a['id']]!);
      return d!=0?d:(a['sort_order'] as int).compareTo(b['sort_order'] as int);
    });return out;
  }
  Future<List<Map<String,Object?>>> allForms(int id) async {
    final rows=await _visibleQuery('SELECT surface,analysis_it,analysis_code FROM form WHERE entry_id=? ORDER BY surface,analysis_code',[id]);
    if(!await expanded)return rows;
    final extra=await _visibleQuery('SELECT surface,ud,analysis_code FROM app_morphology_lookup WHERE entry_id=? ORDER BY surface,analysis_code',[id]);
    return [...rows,...extra.map((r)=>{...r,'analysis_it':morphLabel(r)})];
  }
  Future<List<SearchHit>> candidateEntries(int id) async {
    if(!await expanded)return [];
    final rows=await _visibleQuery('SELECT e.* FROM app_morphology_link l JOIN entry e ON e.id=l.entry_id WHERE l.paradigm_id=? ORDER BY e.id',[id]);
    return rows.map((r)=>hit(r,0)).toList();
  }
  /// Counts refer to the installed, immutable dictionary, not a remote service.
  Future<Map<String,int>> statistics() async {
    try{return await (_statistics ??= _computeStatistics());}catch(_){_statistics=null;rethrow;}
  }
  Future<Map<String,int>> _computeStatistics() async {
    final row=(await _visibleQuery('''
      SELECT
        (SELECT count(DISTINCT search_key) FROM entry) AS lemmi,
        (SELECT count(*) FROM entry) AS voci,
        (SELECT count(DISTINCT s.id) FROM sense s JOIN sense_text t ON t.sense_id=s.id WHERE t.lang='it') AS accezioni,
        (SELECT count(*) FROM form) AS analisi,
        (SELECT count(DISTINCT search_key) FROM form) AS forme,
        (SELECT count(*) FROM classical_example) AS autori,
        (SELECT count(*) FROM example_draft) AS esempi,
        (SELECT count(*) FROM demo_locution) AS locuzioni,
        (SELECT count(*) FROM demo_editorial_note) AS note,
        (SELECT count(*) FROM grammar_topic) AS grammatica
    ''')).single;
    final result=row.map((k,v)=>MapEntry(k,(v as num).toInt()));
    if(await expanded){
      final x=(await _visibleQuery('''SELECT (SELECT count(*) FROM morphology_form) AS analisi_acquisite,(SELECT count(*) FROM app_morphology_entry) AS paradigmi,(SELECT count(*) FROM (SELECT search_key FROM morphology_form UNION SELECT search_key FROM form)) AS forme''')).single;
      result['analisi_acquisite']=(x['analisi_acquisite'] as num).toInt();result['paradigmi']=(x['paradigmi'] as num).toInt();result['analisi']=result['analisi']!+result['analisi_acquisite']!;result['forme']=(x['forme'] as num).toInt();
    }
    final coverage=(await _visibleQuery("""
      WITH coverage AS (
        SELECT s.id, max(CASE WHEN t.lang='it' AND length(trim(t.text))>0 THEN 1 ELSE 0 END) AS translated,
          max(CASE WHEN t.lang='it' AND length(trim(t.text))>0 AND t.review_status='draft' THEN 1 ELSE 0 END) AS draft
        FROM sense s LEFT JOIN sense_text t ON t.sense_id=s.id GROUP BY s.id
      )
      SELECT count(*) AS accezioni_totali, coalesce(sum(translated),0) AS accezioni_con_testo,
        coalesce(sum(1-translated),0) AS accezioni_senza_testo,
        coalesce(sum(draft),0) AS accezioni_con_bozza
      FROM coverage
    """)).single;
    result.addAll(coverage.map((k,v)=>MapEntry(k,(v as num).toInt())));
    return result;
  }
  Future<List<Map<String,Object?>>> grammarTopics()=>db.query('grammar_topic',orderBy:'id');
  Future<List<Map<String,Object?>>> formDetails(int id,String surface)=>_visibleQuery('''
      SELECT f.surface,f.analysis_it,g.label_it,g.explanation_it FROM form f
      LEFT JOIN form_topic ft ON ft.form_id=f.id
      LEFT JOIN grammar_topic g ON g.id=ft.topic_id
      WHERE f.entry_id=? AND f.search_key=? ORDER BY f.id''',[id,latinKey(surface)]);
  Future<List<SearchHit>> dueBookmarks(int nowMs) async{
    final rows=await prefs.rawQuery('''SELECT b.entry_id FROM bookmark b
      LEFT JOIN review_state r ON r.entry_id=b.entry_id
      WHERE r.due_ms IS NULL OR r.due_ms<=? ORDER BY coalesce(r.due_ms,0),b.entry_id''',[nowMs]);
    final result=<SearchHit>[];
    for(final r in rows){
      final e=await db.query('entry',where:'id=?',whereArgs:[r['entry_id']]);
      if(e.isNotEmpty)result.add(hit(e.first,0));
    }
    return result;
  }
  Future<void> grade(int id,bool known,int nowMs) async{
    await prefs.transaction((txn) async{
      if((await txn.query('bookmark',where:'entry_id=?',whereArgs:[id])).isEmpty)return;
      final rows=await txn.query('review_state',where:'entry_id=?',whereArgs:[id]);
      final previous=rows.isEmpty?0:rows.first['interval_days'] as int;
      final days=known?(previous<=0?1:previous==1?3:(previous*2).clamp(3,60).toInt()):0;
      final due=nowMs+(known?Duration(days:days):const Duration(minutes:10)).inMilliseconds;
      await txn.insert('review_state',{'entry_id':id,'due_ms':due,'interval_days':days},conflictAlgorithm:ConflictAlgorithm.replace);
    });
    await storage.persistPreferences(prefs);
  }
}

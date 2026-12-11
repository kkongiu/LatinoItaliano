import 'dart:io';
import 'package:flutter/services.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite/sqflite.dart';
import 'search.dart';

class DictionaryRepository {
  final Database db;
  final Database prefs;
  DictionaryRepository(this.db,this.prefs);
  static Future<DictionaryRepository> open() async {
    final root=await getDatabasesPath();
    await Directory(root).create(recursive:true);
    final path=p.join(root,'learning-demo-v1.sqlite');
    if(!await File(path).exists()) {
      final bytes=await rootBundle.load('assets/learning-demo.sqlite');
      final tmp=File('$path.tmp');
      await tmp.writeAsBytes(bytes.buffer.asUint8List(bytes.offsetInBytes,bytes.lengthInBytes),flush:true);
      await tmp.rename(path);
    }
    final db=await openDatabase(path,readOnly:true);
    final meta=await db.query('build_metadata',where:'key=?',whereArgs:['release_status']);
    if(meta.isEmpty || meta.first['value']!='DEMONSTRATION_ONLY') {
      await db.close();throw StateError('Database dimostrativo non riconosciuto');
    }
    final prefs=await openDatabase(p.join(root,'learning-prefs-v1.sqlite'),version:1,onCreate:(d,v) async {
      await d.execute('CREATE TABLE pref(k TEXT PRIMARY KEY, v TEXT NOT NULL)');
      await d.execute('CREATE TABLE bookmark(entry_id INTEGER PRIMARY KEY)');
    });
    return DictionaryRepository(db,prefs);
  }
  Future<Map<String,String>> settings() async =>
    {for(final r in await prefs.query('pref')) r['k'] as String:r['v'] as String};
  Future<void> save(String k,String v) async {
    await prefs.insert('pref',{'k':k,'v':v},conflictAlgorithm:ConflictAlgorithm.replace);
  }
  Future<bool> isSaved(int id) async => (await prefs.query('bookmark',where:'entry_id=?',whereArgs:[id])).isNotEmpty;
  Future<void> toggleSaved(int id) async {
    if(await isSaved(id)) {await prefs.delete('bookmark',where:'entry_id=?',whereArgs:[id]);}
    else {await prefs.insert('bookmark',{'entry_id':id});}
  }
  SearchHit hit(Map<String,Object?> r,int tier,{int distance=0,List<String> analyses=const []}) =>
    SearchHit(id:r['id'] as int,lemma:r['lemma'] as String,pos:r['pos'] as String,
      paradigm:r['paradigm'] as String? ?? '',tier:tier,distance:distance,analyses:analyses);
  Future<List<SearchHit>> search(String input,{bool reverse=false,bool savedOnly=false}) async {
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
      final rows=await db.rawQuery('''SELECT DISTINCT e.* FROM entry e JOIN sense s ON s.entry_id=e.id
        JOIN sense_text t ON t.sense_id=s.id WHERE t.lang='it' AND instr(lower(t.text),?)>0''',[q]);
      return rankHits(rows.map((r)=>hit(r,0)));
    }
    final direct=await db.query('entry',where:'search_key=?',whereArgs:[k]);
    final form=await db.rawQuery('''SELECT e.*, f.analysis_it FROM form f JOIN entry e ON e.id=f.entry_id
      WHERE f.search_key=? ORDER BY f.id''',[k]);
    final ids=<int,Map<String,Object?>>{};
    final analyses=<int,List<String>>{};
    for(final r in [...direct,...form]){ids[r['id'] as int]=r;}
    for(final r in form){
      final l=analyses.putIfAbsent(r['id'] as int,()=>[]);
      final x=r['analysis_it'] as String;if(!l.contains(x))l.add(x);
    }
    final exactIds=direct.map((r)=>r['id'] as int).toSet();
    final result=ids.entries.map((x)=>hit(x.value,exactIds.contains(x.key)?0:1,
      analyses:analyses[x.key]??[])).toList();
    final prefix=await db.query('entry',where:'search_key>=? AND search_key<? AND search_key<>?',
      whereArgs:[k,k+'\uFFFF',k],limit:100);
    for(final r in prefix){if(!ids.containsKey(r['id'])){ids[r['id'] as int]=r;result.add(hit(r,2));}}
    if(k.length>=3 && result.length<20) {
      for(final r in await db.query('entry',columns:['id','lemma','pos','paradigm','search_key'])){
        if(ids.containsKey(r['id']))continue;
        final candidate=r['search_key'] as String;
        if((candidate.length-k.length).abs()>1)continue;
        final d=editDistance(k,candidate);
        if(d<=1)result.add(hit(r,3,distance:d));
      }
    }
    return rankHits(result);
  }
  Future<List<Map<String,Object?>>> senses(int id) => db.rawQuery('''SELECT s.id,s.sort_order,t.text,
      x.latin_text,x.italian_text FROM sense s JOIN sense_text t ON t.sense_id=s.id
      LEFT JOIN example_draft x ON x.sense_id=s.id
      WHERE s.entry_id=? AND t.lang='it' ORDER BY s.sort_order''',[id]);
  Future<List<Map<String,Object?>>> suggestions(int id,String profile) => db.rawQuery('''
      SELECT s.id,s.sort_order,t.text,g.label_it,g.explanation_it,p.priority
      FROM sense s JOIN sense_text t ON t.sense_id=s.id
      JOIN sense_topic st ON st.sense_id=s.id JOIN grammar_topic g ON g.id=st.topic_id
      JOIN profile_topic p ON p.topic_id=g.id
      WHERE s.entry_id=? AND p.profile_id=? AND t.lang='it'
      ORDER BY p.priority DESC,s.sort_order''',[id,profile]);
}

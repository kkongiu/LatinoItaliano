import 'dart:convert';
import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:latino_italiano/repository.dart';
import 'package:latino_italiano/search.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

const holdout = <String, List<String>>{
  'inciampare': ['offendo','impingo'],
  'ringhiare': ['ringor'],
  'starnutire': ['sternuo'],
  'tossire': ['tussio'],
  'sbadigliare': ['oscito','hio'],
  'guaire': ['ululo','gannio'],
  'sbucciare': ['deglubo','decortico'],
  'risciacquare': ['eluo','abluo'],
  'zoppicare': ['claudico'],
  'buccia': ['cortex','cutis'],
  'recipiente': ['vas'],
  'coperchio': ['operculum'],
  'fune': ['funis','restis'],
  'pozzanghera': ['lacuna','palus'],
  'spazzare': ['verro'],
  'stendere': ['extendo','sterno'],
};
const development = <String,List<String>>{
  'fischiare':['sibilo'], 'rabbrividire':['horreo'], 'mestiere':['ars','officium'],
  'seminare':['sero'], 'congelare':['congelo'], 'ponte':['pons'], 'vedere':['video'],
};
const sentinels = ['zzzzb150nessuna','qqqvvvinventata','zzb150x9999','   '];

void main() {
  test('B150 compares normal, always broad and empty-only broad offline', () async {
    if (Platform.environment['RUN_B150'] != '1') return;
    sqfliteFfiInit();
    final db = await databaseFactoryFfi.openDatabase(File('assets/learning-demo.sqlite').absolute.path,
        options: OpenDatabaseOptions(readOnly: true));
    final prefs = await databaseFactoryFfi.openDatabase(inMemoryDatabasePath);
    addTearDown(() async { await prefs.close(); await db.close(); });
    final repo = DictionaryRepository(db, prefs);
    expect(await repo.hasQuarantineView, isTrue);
    final frozen = (jsonDecode(File('test/b148_holdout.json').readAsStringSync()) as List);
    final prior = (jsonDecode(File('test/benchmark_queries.json').readAsStringSync()) as List);
    final oldQueries = {...development.keys, 'casa','uomo',
      ...[...frozen,...prior].map((c) => (c as Map)['query'] as String)};
    expect(holdout.keys.toSet().intersection(oldQueries),isEmpty);
    final rows = <Map<String,dynamic>>[];
    final eligible = <String>{};
    for (final (label, cases) in [
      ('development', development), ('holdout',holdout),
      ('negative_controls',{for(final s in sentinels) s:<String>[]}),
      ('legacy', {for(final q in oldQueries) q:<String>[]}),
    ]) {
      for (final item in cases.entries) {
        final query=item.key;
        final base=await repo.search(query,reverse:true);
        final broad=await repo.search(query,reverse:true,reverseBroad:true);
        final guarded=base.isEmpty && query.trim().isNotEmpty ? broad : base;
        List<int> ids(List<SearchHit> hits)=>hits.map((h)=>h.id).toList();
        if (base.isNotEmpty || query.trim().isEmpty) {
          expect(ids(guarded),orderedEquals(ids(base)),reason:query);
        }
        if(label=='negative_controls') expect(guarded,isEmpty,reason:query);
        if(label=='holdout' && base.isEmpty && query.trim().isNotEmpty) eligible.add(query);
        final keys=item.value.map(latinKey).toSet();
        int? rank(List<SearchHit> hits){
          final i=hits.indexWhere((h)=>keys.contains(latinKey(h.lemma)));
          return i<0?null:i+1;
        }
        rows.add({'split':label,'query':query,'normal_count':base.length,
          'broad_count':broad.length,'guarded_count':guarded.length,
          'normal_rank':rank(base),'broad_rank':rank(broad),'guarded_rank':rank(guarded),
          'guarded_top5':guarded.take(5).map((h)=>latinKey(h.lemma)).toList(),
          'ordered_change':jsonEncode(ids(base))!=jsonEncode(ids(guarded))});
      }
    }
    final opportunities=rows.where((r)=>r['split']=='holdout' && eligible.contains(r['query'])).toList();
    final successes=opportunities.where((r)=>r['guarded_rank'] is int && (r['guarded_rank'] as int)<=5).length;
    final missesWithResults=opportunities.where((r)=>(r['guarded_count'] as int)>0 &&
       !(r['guarded_rank'] is int && (r['guarded_rank'] as int)<=5)).length;
    final reviewGate=opportunities.length>=4 && successes>=2 && missesWithResults<=successes;
    File('b150-fallback.json').writeAsStringSync(jsonEncode({'rows':rows,
      'holdout_empty':opportunities.length,'holdout_recovered_top5':successes,
      'holdout_new_without_target_top5':missesWithResults,'eligible_for_manual_review':reviewGate}));
  },timeout:const Timeout(Duration(minutes:20)));
}

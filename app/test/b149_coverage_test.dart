import 'dart:convert';
import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:latino_italiano/repository.dart';
import 'package:latino_italiano/search.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

void main() {
  test('B149 separates retrieval from ranking in the real offline repository', () async {
    if (Platform.environment['RUN_B149'] != '1') return;
    sqfliteFfiInit();
    final db = await databaseFactoryFfi.openDatabase(File('assets/learning-demo.sqlite').absolute.path,
        options: OpenDatabaseOptions(readOnly: true));
    final prefs = await databaseFactoryFfi.openDatabase(inMemoryDatabasePath);
    addTearDown(() async { await prefs.close(); await db.close(); });
    final repo = DictionaryRepository(db, prefs);
    expect(await repo.hasQuarantineView, isTrue);
    final cases = (jsonDecode(File('test/b148_holdout.json').readAsStringSync()) as List)
        .map((x) => Map<String, dynamic>.from(x as Map)).toList();
    cases.addAll([
      {'query':'ponte','targets':['pons']},
      {'query':'vedere','targets':['video']},
      {'query':'casa','targets':['domus','aedes']},
      {'query':'uomo','targets':['homo','vir']},
    ]);
    final rows = <Map<String, dynamic>>[];
    for (final c in cases) {
      final query = c['query'] as String;
      final keys = (c['targets'] as List).cast<String>().map(latinKey).toSet();
      final normal = await repo.search(query, reverse:true);
      final broad = await repo.search(query, reverse:true, reverseBroad:true);
      expect(normal.map((x)=>x.id).toSet().difference(broad.map((x)=>x.id).toSet()),isEmpty,reason:query);
      int? rank(List<SearchHit> h) {
        final i=h.indexWhere((v)=>keys.contains(latinKey(v.lemma)));
        return i<0?null:i+1;
      }
      final first=rank(normal), relaxed=rank(broad);
      final refs=<Map<String, dynamic>>[];
      for (final k in keys) {
        final heads=await db.rawQuery('SELECT id,pos FROM entry WHERE search_key=? ORDER BY id',[k]);
        final ids=heads.map((h)=>h['id'] as int).toSet();
        final translations=await db.rawQuery("""
           SELECT t.text, s.entry_id FROM b143_visible_sense_text t JOIN sense s ON s.id=t.sense_id
           JOIN entry e ON e.id=s.entry_id
           WHERE e.search_key=? AND t.lang='it' AND length(trim(t.text))>0
        """,[k]);
        final tiers=<int>{};
        for (final v in translations) {
          final t=v['text'] as String;
          if (!t.toLowerCase().contains(query.toLowerCase())) continue;
          final tier=italianMatchTier(query,t);
          if(tier!=null) tiers.add(tier);
        }
        final sorted=tiers.toList()..sort();
        refs.add({'key':k,'heads':heads,'visible_italian_rows':translations.length,'matching_tiers':sorted,
          'default_hit_ids':normal.where((v)=>ids.contains(v.id)).map((v)=>v.id).toList(),
          'broad_hit_ids':broad.where((v)=>ids.contains(v.id)).map((v)=>v.id).toList()});
      }
      final bucket=first!=null?(first<=5?'top5':'ordering'):
          relaxed!=null?'broad_only':
          refs.every((r)=>(r['heads'] as List).isEmpty)?'no_exact_headword':
          refs.every((r)=>r['visible_italian_rows']==0)?'no_visible_italian':
          'not_retrieved_with_these_words';
      rows.add({'query':query,'rank_default':first,'rank_broad':relaxed,'default_count':normal.length,
          'broad_count':broad.length,'bucket':bucket,'references':refs});
    }
    expect(rows.length,35);
    final counts=<String,int>{};
    for(final r in rows){final s=r['bucket'] as String; counts[s]=(counts[s]??0)+1;}
    File('b149-coverage.json').writeAsStringSync(jsonEncode({'cases':rows.length,'counts':counts,'rows':rows}));
  },timeout:const Timeout(Duration(minutes:20)));
}

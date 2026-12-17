import 'dart:io';
import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:latino_italiano/repository.dart';
import 'package:latino_italiano/search.dart';

void main(){
 test('B148 preserves lexical tiers and retains homonyms',(){
  const noun=SearchHit(id:1,lemma:'a',pos:'sostantivo',paradigm:'',tier:0);
  const contextual=SearchHit(id:2,lemma:'b',pos:'verbo',paradigm:'',tier:1);
  const verb=SearchHit(id:3,lemma:'a',pos:'verbo',paradigm:'',tier:0);
  expect(rankItalianExperiment('amare',[noun,contextual,verb]).map((x)=>x.id),[3,1,2]);
  expect(rankItalianExperiment('casa',[noun,contextual,verb]).map((x)=>x.id),[1,3,2]);
 });
 test('B148 compares actual B147 repository, default and experimental',() async {
  if(Platform.environment['RUN_B148']!='1')return;
  sqfliteFfiInit();
  final db=await databaseFactoryFfi.openDatabase(File('assets/learning-demo.sqlite').absolute.path,options:OpenDatabaseOptions(readOnly:true));
  final prefs=await databaseFactoryFfi.openDatabase(inMemoryDatabasePath);
  addTearDown(() async{await prefs.close();await db.close();});
  final repo=DictionaryRepository(db,prefs);
  List read(String path)=>jsonDecode(File(path).readAsStringSync()) as List;
  final old=read('test/benchmark_queries.json');
  final fresh=read('test/b148_holdout.json');
  final seen=old.where((c)=>c['reverse']==true).map((c)=>c['query']).toSet();
  expect(fresh.every((c)=>!seen.contains(c['query'])),isTrue);
  final output=<Map<String,Object?>>[];
  String sig(SearchHit h)=>jsonEncode([h.id,h.lemma,h.tier,h.pos,h.analyses]);
  for(final c in [...old,...fresh]){
   final q=c['query'] as String;
   final reverse=c['reverse'] as bool;
   final a=await repo.search(q,reverse:reverse);
   final b=await repo.search(q,reverse:reverse,experimentalReverseRank:true);
   expect(a.length,b.length,reason:q);
   expect(a.map(sig).toSet(),b.map(sig).toSet(),reason:q);
   if(!reverse)expect(a.map(sig),b.map(sig),reason:q);
   final targets=(c['targets'] as List?)?.cast<String>().map(latinKey).toSet();
   int? rank(List<SearchHit> xs){
    if(targets==null)return null;
    final idx=xs.indexWhere((x)=>targets.contains(latinKey(x.lemma)));
    return idx<0?null:idx+1;
   }
   output.add({'query':q,'reverse':reverse,'group':c['group'],'fresh':targets!=null,
    'count':a.length,'rank_a':rank(a),'rank_b':rank(b),
    'changed':a.map((x)=>x.id).join(',')!=b.map((x)=>x.id).join(','),
    'top_a':a.take(5).map((x)=>x.lemma).toList(),'top_b':b.take(5).map((x)=>x.lemma).toList()});
  }
  int top1(String side)=>output.where((r)=>r['fresh']==true&&r['group']=='verb'&&r['rank_$side']==1).length;
  final losses=output.where((r)=>r['fresh']==true&&(r['rank_a'] as int? ?? 999)<=5&&(r['rank_b'] as int? ?? 999)>5).length;
  File('b148-ranking-result.json').writeAsStringSync(jsonEncode({'queries':output.length,
   'fresh':fresh.length,'verb_top1_baseline':top1('a'),'verb_top1_candidate':top1('b'),'top5_losses':losses,
   'advance_to_review':top1('b')-top1('a')>=2&&losses==0,'release_allowed':false,'rows':output}));
 },timeout:const Timeout(Duration(minutes:20)));
}

import 'dart:convert';
import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:latino_italiano/repository.dart';
import 'package:latino_italiano/search.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

const holdout=<String,List<String>>{
  'ferro':['ferrum'], 'scudo':['scutum','clipeus'],
  'incudine':['incus'], 'zappa':['sarculum','ligo'],
  'falcetto':['falcula'], 'catena':['catena'],
  'lucchetto':['sera'], 'cassetta':['capsa','arcula'],
  'svegliare':['expergefacio','excito'], 'misurare':['metior','dimetior'],
  'cancellare':['deleo','oblittero'], 'annodare':['nodo'],
  'sciogliere':['soluo'], 'affilare':['acuo','exacuo'],
  'arrotondare':['rotundo'], 'spingere':['pello','impello'],
};
const development=<String,List<String>>{
 'ponte':['pons'], 'vedere':['video'], 'affrettarsi':['festino','propero'],
 'rovesciare':['everto','subverto'], 'salutare':['saluto'],
 'mestiere':['ars','officium'],
};
const b150=<String>{
 'inciampare','ringhiare','starnutire','tossire','sbadigliare','guaire','sbucciare',
 'risciacquare','zoppicare','buccia','recipiente','coperchio','fune','pozzanghera','spazzare','stendere',
};

String glossKey(String x)=>x.toLowerCase().trim().replaceAll(RegExp(r'\s+'),' ')
    .replaceAll(RegExp(r'^[\s“"«]+|[\s”"».,;:]+$'),'');
String signature(SearchHit h)=>'${h.id}:${h.tier}:${h.distance}';

void main(){
 test('B151 prioritizes standalone gloss within original tier only',()async{
  if(Platform.environment['RUN_B151']!='1') return;
  sqfliteFfiInit();
  final db=await databaseFactoryFfi.openDatabase(File('assets/learning-demo.sqlite').absolute.path,
      options:OpenDatabaseOptions(readOnly:true));
  final prefs=await databaseFactoryFfi.openDatabase(inMemoryDatabasePath);
  addTearDown(()async{await prefs.close();await db.close();});
  final repo=DictionaryRepository(db,prefs);
  expect(await repo.hasQuarantineView,isTrue);
  Set<String> read(String name)=>(jsonDecode(File('test/$name').readAsStringSync()) as List)
      .map((x)=>(x as Map)['query'] as String).toSet();
  final previous={...read('b148_holdout.json'),...read('benchmark_queries.json'),...b150,...development.keys};
  expect(holdout.keys.toSet().intersection(previous),isEmpty);
  final rows=<Map<String,dynamic>>[];
  for(final (part,tests) in [('development',development),('holdout',holdout),
      ('legacy', {for(final q in previous.difference(development.keys.toSet())) q:<String>[]})]){
   for(final item in tests.entries){
    final q=item.key;
    final orig=await repo.search(q,reverse:true);
    final exact=<int>{};
    final candidates=orig.where((h)=>h.tier==0).map((h)=>h.id).toList();
    for(var i=0;i<candidates.length;i+=200){
     final ids=candidates.skip(i).take(200).toList();
     final glosses=await db.rawQuery('''
       SELECT s.entry_id,t.text
       FROM b143_visible_sense_text t JOIN sense s ON s.id=t.sense_id
       WHERE t.lang='it' AND s.entry_id IN (${List.filled(ids.length,'?').join(',')})
     ''',ids);
     exact.addAll(glosses.where((r)=>glossKey(r['text'] as String)==glossKey(q))
        .map((r)=>r['entry_id'] as int));
    }
    final rank=[...orig.where((h)=>h.tier==0&&exact.contains(h.id)),
      ...orig.where((h)=>!(h.tier==0&&exact.contains(h.id)))];
    expect(rank.length,orig.length);
    expect(rank.map(signature).toSet(),orig.map(signature).toSet(),reason:q);
    expect(rank.map((h)=>h.tier).toList(),orderedEquals(orig.map((h)=>h.tier).toList()),reason:q);
    expect(rank.where((h)=>h.tier>0).map((h)=>h.id),orderedEquals(orig.where((h)=>h.tier>0).map((h)=>h.id)));
    final targets=item.value.map(latinKey).toSet();
    int? ix(List<SearchHit> h){
      final i=h.indexWhere((v)=>targets.contains(latinKey(v.lemma)));return i<0?null:i+1;
    }
    final a=ix(orig),b=ix(rank);
    rows.add({'part':part,'query':q,'n':orig.length,'standalone':exact.length,
      'from':a,'to':b,'changed':!ListEqualityLocal().same(orig,rank),
      if(part!='legacy')'before':orig.take(5).map((h)=>latinKey(h.lemma)).toList(),
      if(part!='legacy')'after':rank.take(5).map((h)=>latinKey(h.lemma)).toList()});
   }
  }
  final set=rows.where((r)=>r['part']=='holdout');
  final before=set.where((r)=>r['from']==1).length;
  final after=set.where((r)=>r['to']==1).length;
  final lost=set.where((r)=>r['from'] is int&&(r['from'] as int)<=5&&
     (r['to']==null||(r['to'] as int)>5)).length;
  final changes=set.where((r)=>r['changed']==true).length;
  File('b151-ranking.json').writeAsStringSync(jsonEncode({'rows':rows,'before_top1':before,
    'after_top1':after,'top5_losses':lost,'holdout_changed':changes,
    'review_gate':after>=before+2&&lost==0&&changes>=4}));
 },timeout:const Timeout(Duration(minutes:20)));
}
class ListEqualityLocal{
 const ListEqualityLocal();
 bool same(List<SearchHit> a,List<SearchHit> b){
  if(a.length!=b.length)return false;
  for(var i=0;i<a.length;i++){if(a[i].id!=b[i].id)return false;}
  return true;
 }
}

import 'dart:io';
import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:latino_italiano/repository.dart';
import 'package:latino_italiano/search.dart';

void main(){
 test('Italian relevance rules',(){
  expect(italianMatchTier('casa','casa, dimora'),0);
  expect(italianMatchTier('casa','la casa'),1);
  expect(italianMatchTier('casa','tornare a casa'),2);
  expect(italianMatchTier('casa','casale'),isNull);
 });
 test('B123 benchmark actual repository',() async{
  if(Platform.environment['RUN_BENCHMARK']!='1')return;
  sqfliteFfiInit();
  final db=await databaseFactoryFfi.openDatabase(File('assets/learning-demo.sqlite').absolute.path,options:OpenDatabaseOptions(readOnly:true));
  final prefs=await databaseFactoryFfi.openDatabase(inMemoryDatabasePath);
  final repo=DictionaryRepository(db,prefs);
  final cases=jsonDecode(File('test/benchmark_queries.json').readAsStringSync()) as List;
  final report=<Map<String,dynamic>>[];
  for(final c in cases){
   final q=c['query'] as String;
   final reverse=c['reverse'] as bool;
   final sw=Stopwatch()..start();
   final hits=await repo.search(q,reverse:reverse);
   sw.stop();
   final broad=reverse?await db.rawQuery("SELECT DISTINCT e.id FROM entry e JOIN sense s ON s.entry_id=e.id JOIN sense_text t ON t.sense_id=s.id WHERE t.lang='it' AND instr(lower(t.text),?)>0",[q]):[];
   report.add({...Map<String,dynamic>.from(c),'milliseconds':sw.elapsedMicroseconds/1000,'old_count':reverse?broad.length:null,'count':hits.length,'unknown':hits.where((h)=>h.pos=='unknown').length,'top':hits.take(10).map((h)=>{'lemma':h.lemma,'tier':h.tier}).toList(),'lemmas':hits.map((h)=>latinKey(h.lemma)).toSet().toList()});
  }
  File('benchmark-results.json').writeAsStringSync(const JsonEncoder.withIndent('  ').convert(report));
  print('Benchmark completed: ${report.length} queries');
  print(jsonEncode(report.firstWhere((r)=>r['query']=='casa'&&r['reverse']==true)));
  await prefs.close();await db.close();
 },timeout:const Timeout(Duration(minutes:15)));
}

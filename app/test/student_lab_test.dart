import 'dart:io';
import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:latino_italiano/repository.dart';
import 'package:latino_italiano/search.dart';

void main(){
 test('Student Lab pilot: lookup support, not translation score',() async{
  if(Platform.environment['RUN_STUDENT_LAB']!='1')return;
  sqfliteFfiInit();
  final db=await databaseFactoryFfi.openDatabase(File('assets/learning-demo.sqlite').absolute.path,options:OpenDatabaseOptions(readOnly:true));
  final prefs=await databaseFactoryFfi.openDatabase(inMemoryDatabasePath);
  final repo=DictionaryRepository(db,prefs);
  final cases=jsonDecode(File('test/student_cases.json').readAsStringSync()) as List;
  final report=<Map<String,dynamic>>[];
  for(final c in cases){
   final results=<Map<String,dynamic>>[];
   for(final pair in c['targets'] as List){
    final token=pair[0] as String;
    final expected=latinKey(pair[1] as String);
    final sw=Stopwatch()..start();
    final hits=await repo.search(token);
    final rank=hits.indexWhere((h)=>h.tier<=1&&latinKey(h.lemma)==expected);
    sw.stop();
    final choices=<Map<String,dynamic>>[];
    for(final h in hits.where((h)=>h.tier<=1).take(5)){
     final senses=await repo.senses(h.id);
     choices.add({'lemma':h.lemma,'pos':h.pos,'analyses':h.analyses.take(8).toList(),'glosses':senses.take(4).map((s)=>s['text']).toList()});
    }
    results.add({'token':token,'expected':expected,'rank':rank<0?null:rank+1,'ms':sw.elapsedMicroseconds/1000,'choices':choices});
   }
   report.add({'id':c['id'],'school':c['school'],'year':c['year'],'latin':c['latin'],'targets':results,'top1':results.where((r)=>r['rank']==1).length,'top5':results.where((r)=>r['rank']!=null&&(r['rank'] as int)<=5).length,'found':results.where((r)=>r['rank']!=null).length});
  }
  File('student-lab-evidence.json').writeAsStringSync(const JsonEncoder.withIndent('  ').convert(report));
  for(final r in report){print(jsonEncode({'id':r['id'],'targets':(r['targets'] as List).length,'top1':r['top1'],'top5':r['top5'],'found':r['found']}));}
  await prefs.close();await db.close();
 },timeout:const Timeout(Duration(minutes:10)));
}

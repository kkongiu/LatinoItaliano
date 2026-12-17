import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:latino_italiano/repository.dart';
import 'package:latino_italiano/search.dart';

void main(){
 test('B146 integral staging: app lookup, quarantine and morphology regression',() async{
  if(Platform.environment['RUN_B146']!='1')return;
  sqfliteFfiInit();
  final db=await databaseFactoryFfi.openDatabase(File('assets/learning-demo.sqlite').absolute.path,options:OpenDatabaseOptions(readOnly:true));
  final prefs=await databaseFactoryFfi.openDatabase(inMemoryDatabasePath);
  try{
   final repo=DictionaryRepository(db,prefs);
   expect(await repo.hasQuarantineView,isTrue);
   final q=(await db.rawQuery('SELECT count(*) AS n FROM b143_quarantine')).single['n'];
   expect(q,567);
   expect((await db.rawQuery('SELECT count(*) AS n FROM b144_form_provenance')).single['n'],96);
   final rows=await repo.search('discipulis');
   for(final name in ['discipulus','discipula']){
    final h=rows.firstWhere((h)=>h.tier<=1&&latinKey(h.lemma)==latinKey(name));
    expect(h.analyses.any((a)=>a.contains('dativo plurale')),isTrue);
    expect(h.analyses.any((a)=>a.contains('ablativo plurale')),isTrue);
    final forms=await repo.allForms(h.id);
    expect(forms.where((r)=>r['surface']=='discipulis').length,2);
    if(name=='discipulus')expect(await repo.senses(h.id),isNotEmpty);
   }
   final flagged=await db.rawQuery("SELECT DISTINCT s.entry_id FROM b143_quarantine q JOIN sense s ON s.id=q.sense_id");
   for(final r in flagged){
    final id=r['entry_id'] as int;
    final expected=(await db.rawQuery("SELECT count(*) AS n FROM sense s JOIN b143_visible_sense_text t ON t.sense_id=s.id LEFT JOIN example_draft x ON x.sense_id=s.id WHERE s.entry_id=? AND t.lang='it'",[id])).single['n'];
    final senses=await repo.senses(id);
    expect(senses.length,expected);
    expect(senses.any((s)=>s['text'].toString().toLowerCase().contains('unit synonyms for matching user input')),isFalse);
    expect(senses.any((s)=>s['text'].toString().contains('9A004')&&s['text'].toString().toLowerCase().contains('appositamente progettato o modificato')),isFalse);
   }
   final reverse=await repo.search('unit synonyms for matching user input',reverse:true,reverseBroad:true);
   expect(reverse,isEmpty);
   final stats=await repo.statistics();
   final n=(await db.rawQuery("SELECT count(DISTINCT s.id) AS n FROM sense s JOIN b143_visible_sense_text t ON t.sense_id=s.id WHERE t.lang='it'")).single['n'];
   expect(stats['accezioni'],n);
   print('B146_REPOSITORY_OK affected_entries='+flagged.length.toString()+' forms=96');
  }finally{await prefs.close();await db.close();}
 },timeout:const Timeout(Duration(minutes:10)));
}
